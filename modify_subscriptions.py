import stripe
import configparser

# Läs in konfiguration
config = configparser.ConfigParser()
config.read('config.ini')
STRIPE_SECRET_KEY = config['Stripe']['secret_key']

# Sätt din hemliga testnyckel
stripe.api_key = STRIPE_SECRET_KEY

print("--- Lista över kunder ---")

try:
    # Lista kunder (begränsa till t.ex. 10 för att börja med)
    customers = stripe.Customer.list(limit=10)

    if customers.data:
        for customer in customers.data:
            print(f"Kund-ID: {customer.id}, Namn: {customer.name if customer.name else 'N/A'}, E-post: {customer.email if customer.email else 'N/A'}")
    else:
        print("Inga kunder hittades.")

    print(f"\nTotalt antal kunder hämtade (begränsat till 10): {len(customers.data)}")

except stripe.error.AuthenticationError:
    print("Fel: Autentiseringen mot Stripe misslyckades. Kontrollera din API-nyckel i config.ini.")
except stripe.error.StripeError as e:
    print(f"Ett Stripe-fel inträffade: {e}")
except Exception as e:
    print(f"Ett oväntat fel inträffade: {e}")


print("--- ************************************************** ---")
print("--- Lista över kunder och deras aktiva prenumerationer ---")


try:
    # Lista kunder (begränsa till t.ex. 10 för att börja med)
    customers = stripe.Customer.list(limit=10)

    if len(customers.data) > 0: # Enklare syntax
        for customer in customers.data: # Använd .data för att få listan
            customer_id = customer.id
            customer_name = customer.name if customer.name else 'N/A'
            customer_email = customer.email if customer.email else 'N/A'
            print(f"\n--- Kund: {customer_name} ({customer_email}, {customer_id}) ---")

            # Lista prenumerationer för DENNA kunden, endast aktiva
            # Vi kan också expandera 'items.data.price' direkt här för att få prisinformationen med i svaret
            subscriptions = stripe.Subscription.list(
                customer=customer_id,
                status='active', # Filtrera på aktiva prenumerationer
                expand=['data.items.data.price'] # Få prisinformationen direkt
            )

            # --- Korrekt syntax för att kontrollera om listan är tom ---
            if len(subscriptions.data) > 0: # Använd .data här också!
                # --- Korrekt syntax för att iterera över listan ---
                for subscription in subscriptions.data: # Använd .data här också!
                    print(f"  - Prenumeration: {subscription.id} (Status: {subscription.status})")
                    # Gå igenom prenumerationsobjekten (items) för denna prenumeration
                    # --- Korrekt syntax för att iterera över items ---
                    for item in subscription.items: # Använd inte .data här, som vi fastställde tidigare
                        price_id = item.price.id
                        product_id = item.price.product # Hämta produkt-ID från priset
                        unit_amount = item.price.unit_amount / 100 # Konvertera till kronor
                        currency = item.price.currency.upper()
                        # --- Förekommande rad ---
                        # interval = item.price.recurring.interval if item.price.recurring else 'engångs'
                        # --- Ersätt med följande (enklare, ingen 'engångs') ---
                        if item.price.recurring:
                            interval = item.price.recurring.interval
                            interval_count = item.price.recurring.interval_count
                        else:
                            interval = "N/A (Engångs?)" # Ett sätt att visa att det inte är återkommande
                            interval_count = "N/A"
                        # --- Slut på ändring ---

                        print(f"    - Pris-ID: {price_id}")
                        print(f"      Produkt-ID: {product_id}")
                        print(f"      Belopp: {unit_amount} {currency}")
                        print(f"      Intervall: {interval_count} {interval}")
                        print(f"      Kvantitet: {item.quantity}")
                        print("      ---")
            else:
                print("    Ingen aktiv prenumeration hittades för denna kund.")
    else:
        print("Inga kunder hittades.")

    print(f"\n--- Slutfört ---")

except stripe.error.AuthenticationError:
    print("Fel: Autentiseringen mot Stripe misslyckades. Kontrollera din API-nyckel i config.ini.")
except stripe.error.StripeError as e:
    print(f"Ett Stripe-fel inträffade: {e}")
except Exception as e:
    print(f"Ett oväntat fel inträffade: {e}")

