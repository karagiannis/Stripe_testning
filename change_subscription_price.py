import stripe
import configparser

config = configparser.ConfigParser()
config.read('config.ini')
STRIPE_SECRET_KEY = config['Stripe']['secret_key']

def uppdatera_pris(produkt_id, nytt_belopp, valuta="sek", interval="day", interval_count=1):
    # Skapa ett nytt pris
    nytt_pris = stripe.Price.create(
        product=produkt_id,
        unit_amount=int(nytt_belopp * 100),  # Konvertera kronor till ören
        currency=valuta,
        recurring={"interval": interval, "interval_count": interval_count}
    )
    print(f"Nytt pris skapat: {nytt_pris.id}")
    return nytt_pris

def main():
    # Använd din hemliga testnyckel
    stripe.api_key = STRIPE_SECRET_KEY

    print("Steg 1: Läser in dina produkter och deras priser...")

    # Lista alla produkter
    products = stripe.Product.list()

    # Visa produkterna
    print("Dina produkter:")
    for product in products.data:
        print(f"ID: {product.id}, Namn: {product.name}")
        
        # Visa associerade priser för varje produkt
        prices = stripe.Price.list(product=product.id)
        for price in prices.data:
            recurring_info = price.recurring if hasattr(price, 'recurring') and price.recurring else {}
            interval = recurring_info.get('interval', 'engångs') if recurring_info else 'engångs'
            interval_count = recurring_info.get('interval_count', 1) if recurring_info else 1
            
            amount = price.unit_amount / 100  # Konvertera från ören till kronor
            print(f"  Pris ID: {price.id}, Belopp: {amount} {price.currency.upper()}, Intervall: {interval_count} {interval}")

    print("\n--- Steg 1 klart ---")
    print("Kopiera och spara ID för produkten du vill arbeta med (t.ex. 'prod_...').")
    print("Kopiera och spara ID för priset du vill byta ifrån (t.ex. 'price_...').")

    # --- Ny interaktiv del ---
    print("\n--- Interaktiv inmatning för nästa steg ---")
    print("Ange produkt-ID och nytt pris i formatet: <produkt_id> <nytt_pris_i_SEK>")
    print("Exempel: prod_T8Q4NoSIiHr9UX 50")
    user_input = input("-> ").strip()

    try:
        produkt_id_input, nytt_pris_str = user_input.split()
        nytt_pris_input = float(nytt_pris_str)
        print(f"\nDu har angett:")
        print(f"  Produkt-ID: {produkt_id_input}")
        print(f"  Nytt pris: {nytt_pris_input} SEK")
        print("\nFörsöker skapa nytt pris...")
        nytt_pris_objekt = uppdatera_pris(produkt_id_input, nytt_pris_input, valuta="sek", interval="day", interval_count=1)
        # Uppdatera produkten för att använda det nya priset som standardpris
        stripe.Product.modify(
            produkt_id_input,
            default_price=nytt_pris_objekt.id # Använd nytt_pris_objekt, inte nytt_pris_input
        )

        print(f"Nytt pris-ID: {nytt_pris_objekt.id}")
        print("Nytt pris skapat! Du kan nu använda detta ID för att uppdatera en prenumeration.")
    except ValueError:
        print("Felaktigt format. Vänligen ange: <produkt_id> <nytt_pris_i_SEK>")
    except stripe.error.StripeError as e:
        print(f"Ett Stripe-fel inträffade vid skapande av pris: {e}")
    except Exception as e:
        print(f"Ett oväntat fel inträffade vid inmatning eller prisgenerering: {e}")

# Säkerställ att main() endast körs om detta script är huvudprogrammet
if __name__ == "__main__":
    main()
