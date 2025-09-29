import stripe
import configparser

# --- 1. Läs in konfiguration ---
config = configparser.ConfigParser()
config.read('config.ini')
STRIPE_SECRET_KEY = config['Stripe']['secret_key']

# Sätt din hemliga testnyckel
stripe.api_key = STRIPE_SECRET_KEY

# --- Parametrar ---
PRODUCT_NAME = "Starter Plan"
NYTT_PRIS_KRONOR = 50.0  # Exempel: 50 SEK per dag
NYTT_PRIS_VALUTA = "sek"  # Anpassa efter ditt lands valuta
NYTT_PRIS_INTERVALL = "day"  # Exempel: per dag
NYTT_PRIS_INTERVAL_COUNT = 1 # Exempel: varje dag

def hitta_produkter_och_priser():
    """Hämtar produkter och priser, returnerar relevant produkt och dess gamla priser."""
    print(f"Söker efter produkt med namn: {PRODUCT_NAME}")
    alla_produkter = stripe.Product.list(limit=100) # Använd pagination om du har många produkter

    relevant_produkt = None
    for produkt in alla_produkter.data:
        if produkt.name == PRODUCT_NAME:
            relevant_produkt = produkt
            break

    if not relevant_produkt:
        print(f"Kunde inte hitta produkt med namn: {PRODUCT_NAME}")
        return None, None

    print(f"Hittade produkt: {relevant_produkt.name} (ID: {relevant_produkt.id})")

    print(f"Hämtar priser för produkt: {relevant_produkt.id}")
    alla_priser_for_produkten = stripe.Price.list(product=relevant_produkt.id, limit=100)
    gamla_pris_ids = [price.id for price in alla_priser_for_produkten.data]
    print(f"Hittade {len(gamla_pris_ids)} gammalt pris-ID:n: {gamla_pris_ids}")

    return relevant_produkt, gamla_pris_ids

def skapa_nytt_pris(produkt_id, nytt_belopp_kronor, valuta, intervall, interval_count):
    """Skapar ett nytt pris för en given produkt."""
    print(f"Skapar nytt pris: {nytt_belopp_kronor} {valuta.upper()} per {interval_count} {intervall} för produkt {produkt_id}")

    # Kontrollera om ett pris redan existerar med exakt samma parametrar för att undvika dubbletter
    nytt_pris = None
    try:
        alla_priser_for_produkten = stripe.Price.list(product=produkt_id, limit=100)
        for price in alla_priser_for_produkten.data: # <-- Rätt syntax: använd .data
            if (price.unit_amount == int(nytt_belopp_kronor * 100) and
                price.currency == valuta and
                price.recurring and
                price.recurring.get('interval') == intervall and
                price.recurring.get('interval_count') == interval_count):
                print(f"Varning: Ett pris med samma belopp ({price.unit_amount/100} {price.currency.upper()}) och intervall ({price.recurring.get('interval')}) existerar redan: {price.id}")
                confirm = input("Vill du använda detta befintliga pris-ID istället för att skapa ett nytt? (ja/nej): ")
                if confirm.lower() in ['ja', 'j', 'yes', 'y']:
                    nytt_pris = price
                    print("Använder befintligt pris-ID.")
                break # Gå ur loopen efter första matchningen

        if not nytt_pris:
            nytt_pris = stripe.Price.create(
                product=produkt_id,
                unit_amount=int(nytt_belopp_kronor * 100),  # Konvertera till ören
                currency=valuta,
                recurring={"interval": intervall, "interval_count": interval_count}
                # Lägg till ett namn för att enklare identifiera priset senare (valfritt men bra)
                # nickname=f'Uppgradering {nytt_belopp_kronor} {valuta.upper()}/{intervall}'
            )
            print(f"Nytt pris skapat: {nytt_pris.id}")
    except stripe.error.StripeError as e:
        print(f"Fel vid skapande av nytt pris: {e}")
        return None

    return nytt_pris.id



def hitta_och_uppdatera_prenumerationer(gamla_pris_ids, nytt_pris_id):
    """Hämtar och uppdaterar prenumerationer som använder gamla pris-ID:n."""
    print(f"Söker efter prenumerationer som använder något av dessa gamla pris-ID:n: {gamla_pris_ids}")

    # Använd expand för att få prisinformationen direkt i listan
    # Filtrera på aktiva prenumerationer
    prenumerationer = stripe.Subscription.list(
        status='active',
        expand=['data.items.data.price'], # Se till att expandera rätt nivåer
        limit=100 # Använd pagination för många prenumerationer
    )

    uppdaterade_prenumerationer = []
    for prenumeration in prenumerationer.data: # <-- Rätt syntax: använd .data
        behover_uppdateras = False
        uppdateringsobjekt = []

        # --- KORREKT hantering av subscription.items ---
        # Försök hämta 'items' som ett attribut (vilket kan vara ett ListObject om expanderat)
        items_obj = prenumeration.get('items')
        if items_obj and hasattr(items_obj, 'data'):
             print(f"  - Inspekterar prenumeration {prenumeration.id} via get('items').data")
             for objekt in items_obj.data: # <-- Rätt syntax: använd .data från det hämtade objektet
                 # Kolla om detta objekt använder ett av de gamla pris-ID:n
                 if objekt.price.id in gamla_pris_ids:
                     print(f"    -> Matchar prenumerationsobjekt {objekt.id} (Pris: {objekt.price.id})")
                     behover_uppdateras = True
                     # Lägg till uppdateringsinformation för detta objekt
                     # Vi måste ange objektets ID och det nya priset
                     # Vi bevarar kvantiteten om den inte är 1
                     uppdateringsobjekt.append({
                         "id": objekt.id,
                         "price": nytt_pris_id,
                         "quantity": objekt.quantity # Bevara kvantitet
                     })
        else:
             # Om get('items') inte fungerar, prova att anropa metoden subscription.items()
             # Detta är osannolikt att fungera i samma loop som list() används med expand,
             # men är teoretiskt möjligt beroende på SDK-version och konfiguration.
             # Vi loggar detta fall för att förstå strukturen bättre.
             print(f"  - Varning: Kunde inte hitta 'items.data' via get('items') för prenumeration {prenumeration.id}. Försöker som metod...")
             if hasattr(prenumeration, 'items') and callable(prenumeration.items):
                 try:
                     # Detta är osannolikt att fungera korrekt med expand i list()-anropet
                     # och kan ge 'dict_items' eller liknande.
                     items_list_result = prenumeration.items()
                     print(f"    -> Resultat av .items() är typ: {type(items_list_result)}")
                     # Vi kan inte enkelt iterera över detta som en lista med objekt
                     # utan att veta exakt vad det innehåller i ditt fall.
                     # Det är därför bättre att förlita sig på 'expand' och 'get'.
                     print(f"    -> Hoppar över prenumeration {prenumeration.id} - kan inte tolka .items() resultat.")
                 except Exception as e:
                     print(f"    -> Fel vid anrop av .items() för {prenumeration.id}: {e}")
             else:
                 print(f"    -> Ingen 'items' metod hittades för prenumeration {prenumeration.id}.")

        if behover_uppdateras:
            print(f"    -> Uppdaterar prenumeration {prenumeration.id}...")
            try:
                # Anropa Subscription.modify med listan över objekt som ska uppdateras
                uppdaterad_prenumeration = stripe.Subscription.modify(
                    prenumeration.id,
                    items=uppdateringsobjekt
                )
                # --- KORREKT hantering av uppdaterad_prenumeration.items ---
                # Försök hämta 'items' som ett attribut (vilket kan vara ett ListObject om expanderat)
                uppdaterad_items_obj = uppdaterad_prenumeration.get('items')
                if uppdaterad_items_obj and hasattr(uppdaterad_items_obj, 'data'):
                     nya_pris_ids = [item.price.id for item in uppdaterad_items_obj.data if item.id in [u['id'] for u in uppdateringsobjekt]]
                     print(f"    -> Klar! Nytt pris-ID i objekt: {nya_pris_ids}")
                else:
                     # Om get('items') inte fungerar på det uppdaterade objektet heller
                     print(f"    -> Klar! (Kunde inte visa nya pris-ID:n direkt från uppdaterat objekt)")
                # ---
                uppdaterade_prenumerationer.append(prenumeration.id)
            except stripe.error.StripeError as e:
                print(f"    -> Fel vid uppdatering av {prenumeration.id}: {e}")

    print(f"\nTotalt uppdaterade prenumerationer: {len(uppdaterade_prenumerationer)}")
    print(f"ID:n för uppdaterade prenumerationer: {uppdaterade_prenumerationer}")
    return uppdaterade_prenumerationer






def main():
    print("--- Uppdatera alla 'Starter Plan' prenumerationer till nytt pris ---")

    # 1. Hitta produkt och gamla priser
    produkt, gamla_pris_ids = hitta_produkter_och_priser()
    if not produkt or not gamla_pris_ids:
        print("Kan inte fortsätta utan produkt och gamla priser.")
        return

    # 2. Skapa nytt pris
    nytt_pris_id = skapa_nytt_pris(produkt.id, NYTT_PRIS_KRONOR, NYTT_PRIS_VALUTA, NYTT_PRIS_INTERVALL, NYTT_PRIS_INTERVAL_COUNT)
    if not nytt_pris_id:
        print("Kan inte fortsätta utan nytt pris-ID.")
        return

    # 3. Hitta och uppdatera prenumerationer
    uppdaterade = hitta_och_uppdatera_prenumerationer(gamla_pris_ids, nytt_pris_id)

    print("\n--- Klar ---")

if __name__ == "__main__":
    main()
