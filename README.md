# Uscite Instagram di Studio Randazzo

Questo repository pubblica su Instagram i post approvati nell'app "Studio Randazzo Social".

- `coda/`: i post pronti, con immagini e didascalia. Ci entrano solo dopo l'approvazione, al massimo due giorni prima dell'uscita.
- `fatti/`: l'esito di ogni uscita.
- `pubblica.py`: il servizio, eseguito da GitHub Actions ogni 15 minuti.

Il collegamento a Instagram (IG_TOKEN, IG_KEY) sta nei Secrets del repository, mai nei file.
Per fermare tutto: Actions → "Pubblica su Instagram" → "…" → Disable workflow.
