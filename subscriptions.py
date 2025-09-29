import stripe
import configparser

# Läs in konfiguration
config = configparser.ConfigParser()
config.read('config.ini')
STRIPE_SECRET_KEY = config['Stripe']['secret_key']

# Sätt din hemliga testnyckel
stripe.api_key = STRIPE_SECRET_KEY

print("--- Lista prenumerationer för en kund ---")

# Använd en kund-ID från din tidigare utskrift, t.ex. den första
customer_id = "cus_T8UDIviggZmA6v" # Byt till en kund du vill undersöka

try:
    print(f"Hämtar prenumerationer för kund: {customer_id}")
    # Lista prenumerationer för DENNA kunden, endast aktiva
    # Vi kan också expandera 'items.data.price' direkt här för att få prisinformationen med i svaret
    subscriptions = stripe.Subscription.list(
        customer=customer_id,
        status='active', # Filtrera på aktiva prenumerationer
        expand=['data.items.data.price'] # Få prisinformationen direkt
    )

    print(f"Typ av 'subscriptions': {type(subscriptions)}")
    print(f"Har 'subscriptions' attributet 'data'?: {hasattr(subscriptions, 'data')}")
    if hasattr(subscriptions, 'data'):
        print(f"Typ av 'subscriptions.data': {type(subscriptions.data)}")
        print(f"Är 'subscriptions.data' en lista?: {isinstance(subscriptions.data, list)}")
        print(f"Längd av 'subscriptions.data': {len(subscriptions.data)}")

    if len(subscriptions.data) > 0: # Enklare syntax
        print("Itererar över prenumerationer...")
        # --- Korrekt syntax för att iterera över listan med prenumerationer ---
        for subscription in subscriptions.data:
            print(f"  - Prenumeration: {subscription.id} (Status: {subscription.status})")
            # subscription.items är nu ett ListObject tack vare 'expand', men som metod
            print(f"    Typ av 'subscription.items': {type(subscription.items)}")
            print(f"    Har 'subscription.items' attributet 'data'?: {hasattr(subscription.items, 'data')}")
            # Försök komma åt 'items' som ett dictionary-element i StripeObject
            # och sedan ta 'data'-listan ur det objektet.
            # Använd subscription.get('items') för säkerhet
            items_obj = subscription.get('items')
            if items_obj and hasattr(items_obj, 'data'):
                 print(f"    Typ av 'items_obj.data': {type(items_obj.data)}")
                 print(f"    Är 'items_obj.data' en lista?: {isinstance(items_obj.data, list)}")
                 # Iterera över listan med prenumerationsobjekt (items)
                 for item in items_obj.data: # Använd .data från items-objektet
                     price_id = item.price.id
                     product_id = item.price.product # Hämta produkt-ID från priset
                     unit_amount = item.price.unit_amount / 100 # Konvertera till kronor
                     currency = item.price.currency.upper()
                     # --- Hantering av återkommande intervall ---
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
                 print("    Kunde inte hitta 'items.data' som en lista i prenumerationen.")

    else:
        print("Ingen aktiv prenumeration hittades för denna kund.")

    print(f"\n--- Slutfört ---")

except stripe.error.AuthenticationError:
    print("Fel: Autentiseringen mot Stripe misslyckades. Kontrollera din API-nyckel i config.ini.")
except stripe.error.StripeError as e:
    print(f"Ett Stripe-fel inträffade: {e}")
except Exception as e:
    print(f"Ett oväntat fel inträffade: {e}")
    import traceback
    traceback.print_exc() # Skriv ut fullständigt spår för att se exakt var felet uppstår
