from pathlib import Path
from aws_cdk import (
    CfnOutput,
    CfnParameter,
    Duration,
    RemovalPolicy,
    Stack,
    aws_apigateway as apigw,
    aws_dynamodb as dynamodb,
    aws_lambda as _lambda,
    aws_logs as logs,
)
from constructs import Construct


class PeyShopifyBountyStack(Stack):
    """
    Infraestructura 100% AWS CDK para el Shopify Bounty de pey:
    - 3 tablas DynamoDB (órdenes + GSI PeyRefIndex, idempotencia webhooks / estado OAuth y tiendas Shopify OAuth).
    - Lambda Layer puro Python (`segno`) para generación local de QR en <svg>.
    - 6 AWS Lambdas en Python 3.12 (health, OAuth Shopify, cobros/página CoDi®, consulta, webhook Shopify y webhook pey).
    - Amazon API Gateway REST API con CORS, throttling y CfnOutputs para configurar la Shopify App.
    """

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        pey_api_key_param = CfnParameter(
            self,
            "PeyApiKey",
            type="String",
            default=self.node.try_get_context("peyApiKey") or "",
            no_echo=True,
            description="Llave sk_live_ de pey para cobros CoDi en producción",
        )
        pey_webhook_secret_param = CfnParameter(
            self,
            "PeyWebhookSecret",
            type="String",
            default=self.node.try_get_context("peyWebhookSecret") or "",
            no_echo=True,
            description="Secreto whsec_ de Standard Webhooks de pey",
        )
        shopify_client_id_param = CfnParameter(
            self,
            "ShopifyClientId",
            type="String",
            default=self.node.try_get_context("shopifyClientId") or "",
            no_echo=True,
            description="Client ID de la Shopify App",
        )
        shopify_client_secret_param = CfnParameter(
            self,
            "ShopifyClientSecret",
            type="String",
            default=self.node.try_get_context("shopifyClientSecret") or "",
            no_echo=True,
            description="Client Secret de la Shopify App (HMAC OAuth, Webhooks y Proxy)",
        )

        orders_table = dynamodb.Table(
            self,
            "PeyShopifyOrdersTable",
            table_name="pey-shopify-orders",
            partition_key=dynamodb.Attribute(
                name="orderRef", type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            time_to_live_attribute="ttl",
            removal_policy=RemovalPolicy.DESTROY,
        )

        orders_table.add_global_secondary_index(
            index_name="PeyRefIndex",
            partition_key=dynamodb.Attribute(
                name="peyRef", type=dynamodb.AttributeType.STRING
            ),
            projection_type=dynamodb.ProjectionType.ALL,
        )

        webhooks_table = dynamodb.Table(
            self,
            "PeyShopifyWebhooksTable",
            table_name="pey-shopify-webhooks",
            partition_key=dynamodb.Attribute(
                name="webhookId", type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            time_to_live_attribute="ttl",
            removal_policy=RemovalPolicy.DESTROY,
        )

        shops_table = dynamodb.Table(
            self,
            "PeyShopifyShopsTable",
            table_name="pey-shopify-shops",
            partition_key=dynamodb.Attribute(
                name="shopDomain", type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY,
        )

        root_dir = Path(__file__).resolve().parent.parent
        lambda_src = str(root_dir / "backend" / "lambdas")
        layer_dir = str(root_dir / "backend" / "layer")

        segno_layer = _lambda.LayerVersion(
            self,
            "SegnoQrLayer",
            code=_lambda.Code.from_asset(layer_dir),
            compatible_runtimes=[_lambda.Runtime.PYTHON_3_12],
            description="Pure-Python segno library for inline SVG CoDi QR rendering",
        )

        common_env = {
            "ORDERS_TABLE": orders_table.table_name,
            "WEBHOOKS_TABLE": webhooks_table.table_name,
            "SHOPS_TABLE": shops_table.table_name,
            "PEY_BASE_URL": "https://api.pey.mx",
            "PEY_API_KEY": pey_api_key_param.value_as_string,
            "PEY_WEBHOOK_SECRET": pey_webhook_secret_param.value_as_string,
            "SHOPIFY_CLIENT_ID": shopify_client_id_param.value_as_string,
            "SHOPIFY_CLIENT_SECRET": shopify_client_secret_param.value_as_string,
            "SHOPIFY_SCOPES": "read_orders,write_orders,write_draft_orders",
        }

        def make_lambda(logical_id: str, handler_name: str, layers=None) -> _lambda.Function:
            log_group = logs.LogGroup(
                self,
                f"{logical_id}LogGroup",
                retention=logs.RetentionDays.ONE_MONTH,
                removal_policy=RemovalPolicy.DESTROY,
            )
            return _lambda.Function(
                self,
                logical_id,
                runtime=_lambda.Runtime.PYTHON_3_12,
                handler=handler_name,
                code=_lambda.Code.from_asset(lambda_src),
                layers=layers or [],
                timeout=Duration.seconds(15),
                memory_size=256,
                log_group=log_group,
                environment=common_env,
            )

        health_fn = make_lambda("HealthFunction", "handlers.health_check")
        shopify_auth_fn = make_lambda("ShopifyAuthFunction", "handlers.shopify_auth")
        create_charge_fn = make_lambda(
            "CreateChargeFunction", "handlers.create_charge_or_page", layers=[segno_layer]
        )
        get_status_fn = make_lambda("GetStatusFunction", "handlers.get_charge_status")
        shopify_wh_fn = make_lambda(
            "ShopifyWebhookFunction", "handlers.handle_shopify_webhook", layers=[segno_layer]
        )
        pey_wh_fn = make_lambda("PeyWebhookFunction", "handlers.handle_pey_webhook")

        shops_table.grant_read_write_data(shopify_auth_fn)
        shops_table.grant_read_write_data(shopify_wh_fn)
        shops_table.grant_read_write_data(pey_wh_fn)
        shops_table.grant_read_write_data(create_charge_fn)
        shops_table.grant_read_write_data(get_status_fn)

        orders_table.grant_read_write_data(create_charge_fn)
        orders_table.grant_read_write_data(get_status_fn)
        orders_table.grant_read_write_data(shopify_wh_fn)
        orders_table.grant_read_write_data(pey_wh_fn)
        orders_table.grant_read_data(health_fn)

        webhooks_table.grant_read_write_data(pey_wh_fn)
        webhooks_table.grant_read_write_data(shopify_wh_fn)
        webhooks_table.grant_read_write_data(shopify_auth_fn)

        api = apigw.RestApi(
            self,
            "PeyShopifyApi",
            rest_api_name="pey-shopify-codi-api",
            description="Backend serverless en Python para app CoDi® (pey) en Shopify",
            deploy_options=apigw.StageOptions(
                stage_name="prod",
                throttling_rate_limit=50,
                throttling_burst_limit=100,
            ),
            default_cors_preflight_options=apigw.CorsOptions(
                allow_origins=apigw.Cors.ALL_ORIGINS,
                allow_methods=["GET", "POST", "OPTIONS"],
                allow_headers=[
                    "Content-Type",
                    "X-Shopify-Hmac-Sha256",
                    "X-Pey-Shopify-Signature",
                    "X-Pey-Shopify-Timestamp",
                    "Authorization",
                ],
            ),
        )

        api.root.add_method("GET", apigw.LambdaIntegration(health_fn))
        api.root.add_resource("demo").add_resource("charge").add_method(
            "POST", apigw.LambdaIntegration(create_charge_fn)
        )
        api.root.add_resource("health").add_method("GET", apigw.LambdaIntegration(health_fn))

        shopify_res = api.root.add_resource("shopify")
        shopify_res.add_resource("auth").add_method("GET", apigw.LambdaIntegration(shopify_auth_fn))
        shopify_res.add_resource("callback").add_method("GET", apigw.LambdaIntegration(shopify_auth_fn))

        charges_res = api.root.add_resource("charges")
        charges_res.add_method("POST", apigw.LambdaIntegration(create_charge_fn))
        charges_res.add_resource("{orderRef}").add_method("GET", apigw.LambdaIntegration(get_status_fn))

        pay_res = api.root.add_resource("pay")
        pay_res.add_method("GET", apigw.LambdaIntegration(create_charge_fn))
        pay_res.add_resource("{orderRef}").add_method("GET", apigw.LambdaIntegration(create_charge_fn))

        webhooks_res = api.root.add_resource("webhooks")
        webhooks_shopify = webhooks_res.add_resource("shopify")
        webhooks_shopify.add_resource("orders-create").add_method(
            "POST", apigw.LambdaIntegration(shopify_wh_fn)
        )
        webhooks_shopify.add_resource("app-uninstalled").add_method(
            "POST", apigw.LambdaIntegration(shopify_wh_fn)
        )
        webhooks_res.add_resource("pey").add_method("POST", apigw.LambdaIntegration(pey_wh_fn))

        base_url = api.url.rstrip("/")
        CfnOutput(self, "ApiBaseUrl", value=base_url)
        CfnOutput(self, "HealthUrl", value=f"{base_url}/health")
        CfnOutput(self, "ShopifyAuthUrl", value=f"{base_url}/shopify/auth")
        CfnOutput(self, "ShopifyCallbackUrl", value=f"{base_url}/shopify/callback")
        CfnOutput(
            self,
            "ShopifyOrdersWebhookUrl",
            value=f"{base_url}/webhooks/shopify/orders-create",
        )
        CfnOutput(self, "PeyWebhookUrl", value=f"{base_url}/webhooks/pey")
        CfnOutput(self, "OrdersTableName", value=orders_table.table_name)
        CfnOutput(self, "WebhooksTableName", value=webhooks_table.table_name)
        CfnOutput(self, "ShopsTableName", value=shops_table.table_name)
