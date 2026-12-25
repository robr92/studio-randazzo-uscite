# Uscite Instagram di Studio Randazzo

Questo repository pubblica su Instagram i post approvati nell'app "Studio Randazzo Social".

- `coda/`: i post pronti, con immagini e didascalia. Ci entrano solo dopo l'approvazione, al massimo due giorni prima dell'uscita.
- `fatti/`: l'esito di ogni uscita.
- `pubblica.py`: il servizio, eseguito da GitHub Actions ogni 15 minuti.

Il collegamento a Instagram (IG_TOKEN, IG_KEY) sta nei Secrets del repository, mai nei file.
Per fermare tutto: Actions → "Pubblica su Instagram" → "…" → Disable workflow.

## Orario di uscita

Il cron di GitHub non è puntuale (nei primi giorni i giri sono partiti a 4-5 ore di distanza).
Per questo `veglia.py` aspetta il prossimo post in coda dentro un giro: se mancano meno di 5 h 20 min
dorme fino all'orario e pubblica, altrimenti dorme e rilancia un nuovo giro (massimo 6 ore per giro).
La catena parte quando l'attività giornaliera aggiunge post in `coda/`; il cron resta come riserva.
Un post già segnato in `fatti/` non viene mai ripubblicato.
