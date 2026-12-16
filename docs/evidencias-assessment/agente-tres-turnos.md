# Demonstração do agente em três turnos

Executei a CLI do E-ComShield com o Gemini `gemini-3.1-flash-lite` no modo padrão. Usei o fluxo `--demo`, com três mensagens sintéticas, o mesmo ID de sessão e um arquivo SQLite temporário. A API FastAPI rodou localmente com Uvicorn e uma conta de demonstração.

| Turno | Mensagem sintética | Intenção classificada | Probabilidade estimada | Trecho da resposta observada |
| --- | --- | --- | --- | --- |
| 1 | I want to track my order. | `track_order` | 66,19% | “To track your order, you could check the tracking code within your order details.” |
| 2 | Can I get a refund for that order? | `get_refund` | 96,74% | “You could check if your order meets the return conditions to qualify for a refund.” |
| 3 | How do I change the shipping address? | `change_shipping_address` | 97,67% | “You could verify if an address change is still available in your order details before the item is shipped.” |

Nos três turnos, o agente chamou `classificar_intencao` e `consultar_faq` antes de responder. As três classificações corresponderam às intenções esperadas, e cada resposta orientou o cliente sobre a solicitação daquele turno. O [registro de persistência](../evidencias-tp5/agente-persistencia.md) documenta separadamente a recuperação de contexto após reinício e o isolamento entre IDs de sessão.
