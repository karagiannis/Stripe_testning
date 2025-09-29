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

    if len(customers.data) > 0: # Enklare syntax
        for customer in customers.data: # Använd .data för att få listan
            customer_id = customer.id
            customer_name = customer.name if customer.name else 'N/A'
            customer_email = customer.email if customer.email else 'N/A'
            print(f"Kund-ID: {customer_id}, Namn: {customer_name}, E-post: {customer_email}")
    else:
        print("Inga kunder hittades.")

    print(f"\nTotalt antal kunder hämtade (begränsat till 10): {len(customers.data)}")

except stripe.error.AuthenticationError:
    print("Fel: Autentiseringen mot Stripe misslyckades. Kontrollera din API-nyckel i config.ini.")
except stripe.error.StripeError as e:
    print(f"Ett Stripe-fel inträffade: {e}")
except Exception as e:
    print(f"Ett oväntat fel inträffade: {e}")
