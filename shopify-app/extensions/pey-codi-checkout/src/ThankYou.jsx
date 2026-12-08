import { useEffect, useState } from 'react';
import {
  Banner,
  BlockStack,
  Button,
  Text,
  reactExtension,
  useOrder,
  useSettings,
  useShop,
  useTotalAmount,
} from '@shopify/ui-extensions-react/checkout';

export default reactExtension('purchase.thank-you.block.render', () => <PeyCoDiThankYou />);

function PeyCoDiThankYou() {
  const order = useOrder();
  const shop = useShop();
  const totalAmount = useTotalAmount();
  const { api_base_url: apiBaseUrl, demo_mode: demoMode } = useSettings();
  const [charge, setCharge] = useState(null);
  const [statusText, setStatusText] = useState('Listo para pagar con CoDi® sin comisiones');

  const cleanBase = String(apiBaseUrl || '').replace(/\/+$/, '');
  const numericId = order?.id?.split('/').pop() || '';
  const realAmount = Number(totalAmount?.amount || 0);

  useEffect(() => {
    if (!numericId || realAmount <= 0) return;
    // Enruta vía Shopify App Proxy (/apps/pey-codi/charges) para validar firma de tienda sin exponer secretos
    fetch('/apps/pey-codi/charges', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        orderId: numericId,
        orderGid: order.id,
        orderName: order.name,
        shopDomain: shop?.myshopifyDomain || '',
        amount: realAmount,
        demoMode: Boolean(demoMode),
        paymentMethod: 'qr',
      }),
    })
      .then((r) => r.json())
      .then((d) => {
        if (d && d.orderRef) {
          setCharge(d);
          setStatusText('Escanea el QR CoDi® para liquidar tu pedido automáticamente');
        }
      })
      .catch(() => {});
  }, [numericId, realAmount, demoMode]);

  if (!cleanBase) {
    return (
      <Banner title="CoDi® sin comisiones (pey)" status="info">
        <Text>Configura `api_base_url` en la extensión para habilitar el enlace CoDi®.</Text>
      </Banner>
    );
  }

  return (
    <Banner title="Pago instantáneo con CoDi® vía pey" status="info">
      <BlockStack spacing="tight">
        <Text>{statusText}</Text>
        {charge?.orderRef && (
          <Button to={`${cleanBase}/pay/${encodeURIComponent(charge.orderRef)}`}>
            Abrir código QR CoDi®
          </Button>
        )}
      </BlockStack>
    </Banner>
  );
}
