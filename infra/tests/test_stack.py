import sys
import unittest
from pathlib import Path

import aws_cdk as cdk
from aws_cdk import assertions

INFRA_DIR = str(Path(__file__).resolve().parent.parent)
if INFRA_DIR not in sys.path:
    sys.path.insert(0, INFRA_DIR)

from stack import PeyShopifyBountyStack  # noqa: E402


class TestPeyShopifyBountyStack(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app = cdk.App()
        stack = PeyShopifyBountyStack(app, "TestPeyShopifyBountyStack")
        cls.template = assertions.Template.from_stack(stack)

    def test_dynamodb_tables_and_gsi(self):
        self.template.resource_count_is("AWS::DynamoDB::Table", 3)

        self.template.has_resource_properties(
            "AWS::DynamoDB::Table",
            {
                "TableName": "pey-shopify-orders",
                "BillingMode": "PAY_PER_REQUEST",
                "TimeToLiveSpecification": {"AttributeName": "ttl", "Enabled": True},
                "GlobalSecondaryIndexes": assertions.Match.array_with(
                    [
                        assertions.Match.object_like(
                            {
                                "IndexName": "PeyRefIndex",
                                "KeySchema": [{"AttributeName": "peyRef", "KeyType": "HASH"}],
                            }
                        )
                    ]
                ),
            },
        )

        self.template.has_resource_properties(
            "AWS::DynamoDB::Table",
            {
                "TableName": "pey-shopify-webhooks",
                "TimeToLiveSpecification": {"AttributeName": "ttl", "Enabled": True},
            },
        )

        self.template.has_resource_properties(
            "AWS::DynamoDB::Table",
            {
                "TableName": "pey-shopify-shops",
                "BillingMode": "PAY_PER_REQUEST",
            },
        )

    def test_python_lambdas_layer_and_parameters(self):
        self.template.resource_count_is("AWS::Lambda::Function", 6)
        self.template.resource_count_is("AWS::Lambda::LayerVersion", 1)
        self.template.resource_count_is("AWS::Logs::LogGroup", 6)

        for param_name in (
            "PeyApiKey",
            "PeyWebhookSecret",
            "ShopifyClientId",
            "ShopifyClientSecret",
        ):
            self.template.has_parameter(param_name, {"NoEcho": True})

        for handler in (
            "handlers.health_check",
            "handlers.shopify_auth",
            "handlers.create_charge_or_page",
            "handlers.get_charge_status",
            "handlers.handle_shopify_webhook",
            "handlers.handle_pey_webhook",
        ):
            self.template.has_resource_properties(
                "AWS::Lambda::Function",
                {"Runtime": "python3.12", "Handler": handler},
            )

    def test_api_gateway_and_outputs(self):
        self.template.resource_count_is("AWS::ApiGateway::RestApi", 1)
        self.template.has_resource_properties(
            "AWS::ApiGateway::Stage",
            {
                "StageName": "prod",
                "MethodSettings": assertions.Match.array_with(
                    [
                        assertions.Match.object_like(
                            {"ThrottlingBurstLimit": 100, "ThrottlingRateLimit": 50}
                        )
                    ]
                ),
            },
        )

        for output_key in (
            "ApiBaseUrl",
            "HealthUrl",
            "ShopifyAuthUrl",
            "ShopifyCallbackUrl",
            "ShopifyOrdersWebhookUrl",
            "PeyWebhookUrl",
            "OrdersTableName",
            "WebhooksTableName",
            "ShopsTableName",
        ):
            self.template.has_output(output_key, {})


if __name__ == "__main__":
    unittest.main()
