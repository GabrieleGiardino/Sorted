# Audit tecnico indicizzazione SortedBros

Data: 26 ottobre 2026. Correzioni nel workspace; nessun deploy o push eseguito.

## Architettura e versione canonica

Sito HTML/CSS/JavaScript statico, senza framework, build frontend o middleware.
La produzione risponde con `server: Netlify`; `netlify.toml` pubblica la root.
Due Netlify Functions gestiscono checkout e webhook Stripe. `vercel.json` e' una
configurazione alternativa, non l'hosting attualmente verificato.

La versione canonica e' **https://sortedbros.com**, senza www. Le pagine in
directory usano lo slash finale. Privacy mantiene `/privacy.html`, che sul live
risponde gia' 200 ed e' usato nei link esistenti.

## Riscontri e correzioni

| URL / segnale | Prima (HTTP pubblico o codice) | Correzione locale |
| --- | --- | --- |
| `/en/landing` | 301 `/en` -> 301 `/en/` -> 200 | Legacy conservato, 301 diretto `/en/` |
| `/en/landing/` | Alias legacy | Destinazione diretta `/en/` |
| Sitemap inglese | `/en` reindirizza; canonical HTML `/en/` | Sitemap e link del logo usano `/en/` |
| `/index.html`, `/*/index.html` | La home esplicita risponde 200, duplicando `/` | 301 alle directory corrispondenti |
| Hreflang | HTML inglese associa landing; sitemap associa home e landing alla stessa pagina inglese | Gruppo reciproco home IT / EN; landing autonoma |
| `/privacy.html` | 200 ma nessun canonical | Canonical assoluto autoreferenziale |
| `/shop/altri-servizi/` | 200, canonical valido, assente dalla sitemap | Aggiunto alla sitemap |
| `/thanks.html` | 200, indicizzabile | Meta robots e header `noindex, follow` |
| `/checkout-success.html` | Gia' meta noindex | Aggiunto header difensivo; ritorni Stripe invariati |
| `/casi-studio/mork-tattoo-studio/` | 404 pubblico; file presente localmente | Canonical e sitemap locali validi; richiede pubblicazione |

`robots.txt` consente la scansione e dichiara la sitemap sul dominio canonico:
nessuna modifica necessaria. Le pagine di conferma non vengono bloccate in robots,
cosi' Google puo' leggere il noindex. Tutte le 22 pagine locali indicizzabili hanno
un solo canonical assoluto autoreferenziale e sono nella sitemap. Le due pagine
di conferma restano fuori dalla sitemap. Non sono stati modificati prezzi,
carrello, richieste checkout, funzioni, webhook, form o destinazioni di pagamento.

## Test eseguiti

- `python3 scripts/audit-seo.py`: 24 documenti, 22 indicizzabili, zero errori.
  Controlla canonical, copertura sitemap, duplicati, hreflang reciproci, link
  interni, slash delle directory e robots.txt; non certifica la scelta di Google.
- HTTP locale con `ThreadingHTTPServer`: tutte le 24 pagine restituiscono 200.
  Il server statico non emula gli header e l'edge Netlify.
- Parser ufficiali Netlify `@netlify/redirect-parser` e `@netlify/headers-parser`:
  zero errori. Motore ufficiale `@netlify/redirect-matcher`: 11 verifiche passate,
  inclusi alias legacy, directory, root e mancata corrispondenza degli endpoint
  `/.netlify/functions/create-checkout` e `/.netlify/functions/stripe-webhook`.
- `node --check` su entrambe le funzioni: sintassi valida; file non modificati.
- `git diff --check`: nessun errore di whitespace.
- `python3 scripts/audit-seo.py --live --output docs/seo-http-audit-2026-10-26.json`:
  richieste GET a 39 URL, con catene, canonical e X-Robots-Tag registrati nel JSON.
  Il comando segnala problemi sul live e termina intenzionalmente con exit 1.
  Fra le 22 destinazioni canoniche locali, 21 rispondono direttamente 200 sul live;
  Mork risponde 404. Shop, altri servizi, servizi e landing rispondono 200 e non
  presentano noindex negli header o meta rilevati. Nessun loop rilevato nel campione.

Non esiste uno script build nel package.json: questi sono file statici gia'
pubblicabili, non un'applicazione che richiede compilazione.

## Limiti e problemi residui

- Le correzioni non sono ancora online. Il report HTTP fotografa il deploy
  esistente, inclusa la vecchia sitemap e la catena inglese. Dopo il deploy
  rieseguire il comando `--live`: deve terminare con exit 0.
- `http://www.sortedbros.com/` esegue due redirect infrastrutturali (HTTPS, poi
  non-www). Le varianti HTTPS www e HTTP non-www arrivano alla home corretta.
  Nessun link o sitemap locale usa queste varianti. La catena HTTP+www non e'
  eliminata da questo intervento e va eventualmente gestita all'edge hosting.
- `https://sortedbros.netlify.app/shop/` risponde 200. Le pagine pubbliche hanno
  canonical assoluti sul dominio principale, ma l'alias non ha un redirect di
  dominio verificato. Prima di imporlo, controllare se webhook o integrazioni
  usano l'hostname Netlify; un redirect 301 su POST potrebbe interromperli.
- Nel successivo accesso a Search Console sono state recuperate le URL campione:
  vedere la sezione di verifica operativa sotto. La segnalazione di settembre
  riguarda gli alias della home, non la catena inglese.
- Nel workspace preesistevano modifiche a `.gitignore`, al caso Non Solo Gomme
  e un suo logo non tracciato. Non sono state cambiate da questo intervento;
  un deploy della root includerebbe anche quel lavoro e richiede revisione.
- Il precedente blocco crediti Netlify non e' stato ricontrollato: nessun tentativo
  di deploy e nessuna modifica al piano hosting durante questo audit.

## Procedura di pubblicazione e Search Console

1. Rivedere il diff, in particolare il lavoro preesistente Non Solo Gomme.
   Pubblicare sul progetto Netlify esistente conservando funzioni e variabili.
2. Rieseguire `python3 scripts/audit-seo.py --live --output /tmp/sortedbros-seo-live.json`.
   Verificare anche `/en/landing` -> un solo 301 a `/en/` -> 200 e gli alias
   `index.html` -> directory -> 200 nel JSON. Un HTTP locale o un parser non
   sostituiscono questa verifica dell'edge di produzione.
3. In Google Search Console selezionare la proprieta' Dominio `sortedbros.com`.
   Aprire **Indicizzazione > Pagine > Pagina con reindirizzamento** ed esportare
   gli esempi della convalida fallita. Separare alias intenzionali e pagine che
   invece devono essere indicizzate. Per ogni alias controllare la destinazione.
4. In **Sitemap** inviare `https://sortedbros.com/sitemap.xml` e controllare che
   risulti letta correttamente. La sitemap deve contenere `/en/`, non `/en`.
5. In **Controllo URL** verificare `/shop/`, `/shop/altri-servizi/`, `/landing/`,
   `/en/`, le pagine servizi e Mork: eseguire **Testa URL pubblicato**, verificare
   scansione consentita, 200 e canonical dichiarato. Se corretti, usare
   **Richiedi indicizzazione** per le pagine nuove o aggiornate importanti.
6. Avviare **Convalida correzione** solo per problemi effettivamente corretti
   nelle URL campione. Gli alias HTTP/www, senza slash e legacy continuano
   intenzionalmente a essere pagine con reindirizzamento: Google deve indicizzare
   la destinazione e non e' necessario portare a zero quel conteggio.
7. Dopo la nuova scansione confrontare canonical dichiarato e canonical scelto
   da Google. Un test live riuscito conferma l'accessibilita', non garantisce
   indicizzazione o tempi di elaborazione.

Riferimenti: [canonicalizzazione Google](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls),
[redirect Netlify](https://docs.netlify.com/manage/routing/redirects/redirect-options/).

## Verifica operativa in Search Console, 26 ottobre 2026

- Audit HTTP rieseguito: il risultato completo e' in
  `/tmp/sortedbros-seo-live.json`. Esito ancora negativo sulle differenze gia'
  documentate: le modifiche locali non sono pubblicate.
- Sitemap reinviata dall'interfaccia Google. Conferma `Sitemap inviata`, poi
  stato `Riuscita`, invio e ultima lettura 26 ottobre 2026, 19 URL rilevate.
  Google ha riletto il file attualmente online, non quello corretto nel workspace.
- Report Pagine, aggiornato al 23 ottobre: 16 pagine indicizzate.
- `Pagina con reindirizzamento`, convalida fallita il 5 settembre (iniziata il
  16 agosto): i tre esempi sono `http://www.sortedbros.com/`,
  `https://www.sortedbros.com/` e `http://sortedbros.com/`. Tutti arrivano
  correttamente a `https://sortedbros.com/` con 200. Non e' stata rilanciata
  una convalida che pretenderebbe l'indicizzazione degli alias intenzionali.
- `Errore di reindirizzamento`: unico esempio
  `https://sortedbros.com/en/landing`, ultima scansione 7 agosto. Convalida
  gia' iniziata dal 19 agosto. Nessuna nuova convalida avviata: la correzione
  del redirect non e' ancora online.
- Test live Google positivi per `/shop/`, `/landing/`, `/ecommerce-parma/`,
  `/preventivo-sito-internet-parma/`, `/shop/altri-servizi/`,
  `/sito-business-parma/` e `/contenuti-web-parma/`:
  `L'URL e' disponibile per Google`, `La pagina puo' essere indicizzata`.
  L'indice Google riporta shop, e-commerce, preventivo, business e contenuti gia' indicizzati;
  landing e altri servizi risultano ancora sconosciuti all'indice.
- Tentativo di richiesta indicizzazione per shop: Google restituisce
  `Si e' verificato un problema durante l'invio della richiesta di indicizzazione`
  e `Impossibile connettersi al servizio reCAPTCHA`. Nessun invio confermato.
  Non sono state ripetute in serie richieste soggette allo stesso blocco.
