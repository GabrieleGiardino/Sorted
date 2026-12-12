# Recupero visibilità: verifica del 12 dicembre 2026

## Fonte e perimetro

Dati letti nell'interfaccia di Google Search Console della proprietà
`sc-domain:sortedbros.com`. Confronto: **13 novembre–10 dicembre 2026**
contro **16 ottobre–12 novembre 2026**. Report aggiornato quattro ore prima
della lettura. Sono medie di periodo, non posizioni fisse né un confronto
prima/dopo il deploy del 5 dicembre.

| Report | Periodo precedente | Ultimo periodo |
| --- | ---: | ---: |
| Web (testo), impressioni | 609 | 793 |
| Web (testo), clic | 7 | 0 |
| Web (testo), posizione media | 23,1 | 23,3 |
| AI generativa, impressioni | 17 | 12 |
| AI generativa, clic | 0 | 0 |
| AI generativa, pagina sito business, impressioni | 5 | 0 |

| Query esatta nel report Web | Posizione precedente | Posizione recente | Impressioni precedenti / recenti |
| --- | ---: | ---: | --- |
| siti business parma | 15,5 | 14,3 | 19 / 31 |
| landing pages parma | 29,1 | 13,9 | 7 / 17 |
| ecommerce parma | 23,2 | 31,9 | 83 / 82 |
| contenuti sul web parma | 7,9 | 3,5 | 19 / 24 |

Per `siti business parma`, `/blog/` riceve 19 impressioni a posizione media
8,8, mentre `/sito-business-parma/` riceve 12 impressioni a posizione 23.
Questo indica una differenza di rilevanza tra le pagine; non prova che il
blog causi il peggioramento della pagina commerciale.

Indicizzazione (report aggiornato al 7 dicembre): 19 URL indicizzate;
quattro rilevate ma non indicizzate: articolo attività locale, caso Mork,
privacy.html e shop/altri-servizi. L'errore di reindirizzamento risulta con
convalida superata. Le tre varianti di dominio con redirect intenzionale
restano correttamente escluse; non devono diventare copie HTTP 200.

## Intervento

- Blog organizzato come raccolta editoriale, con una sezione distinta che
  conduce ai tre servizi commerciali. Nessun noindex o cambio di canonical.
- Navigazione HTML dei servizi nei footer delle principali pagine di ingresso.
- Pagina business arricchita con strutture spiegate attraverso Cena e Mork.
- Landing concentrata su offerte e campagne, con inclusioni e FAQ coerenti
  con il relativo JSON-LD. Rimossi i pacchetti generici dalla sezione prezzi.
- E-commerce con esempio concreto dello shop SortedBros, distinguendo servizi
  digitali da magazzino e spedizioni; guida ampliata su catalogo e costi.
- Articolo attività locale e caso Mork ampliati con esempi e controlli pratici;
  collegamenti dei casi studio indirizzati al servizio prima del listino.
- Lastmod aggiornati esclusivamente per le pagine effettivamente modificate.

URL, configurazione hosting, prezzi nel catalogo server, carrello, checkout,
webhook e template email non modificati. Le modifiche locali preesistenti di
Non Solo Gomme non fanno parte di questo intervento.

## Verifiche

- `python3 scripts/audit-seo.py`: 24 pagine, 22 indicizzabili, zero errori.
- Parsing di tutti i JSON-LD: esito positivo.
- `git diff --check`: esito positivo.
- Browser locale: percorso blog → sito business, link landing → inclusioni,
  nuove sezioni e navigazione; nessuna immagine caricata risulta mancante.
- Landing verificata anche con viewport ristretto: nessun overflow orizzontale
  nel viewport effettivo riportato dal browser (487 CSS px); e-commerce a
  1800 CSS px. Non è stato eseguito un test fisico su smartphone.

## Come leggere i risultati successivi

Annotare la data effettiva di pubblicazione e controllare la nuova scansione
delle tre pagine commerciali. Confrontare periodi equivalenti e distinguere
query singolari/plurali, ricerche del marchio e del servizio. Valutare clic,
impressioni e pagine mostrate, non soltanto la media complessiva.

Questo intervento non dimostra il recupero dei posizionamenti né delle
citazioni AI. La causa del calo non è stata isolata. Link di clienti, recensioni
e stato di Google Business Profile non risultano verificati da questo audit.

Riferimenti: [link interni](https://developers.google.com/search/docs/crawling-indexing/links-crawlable),
[guida SEO Google](https://developers.google.com/search/docs/fundamentals/seo-starter-guide).
