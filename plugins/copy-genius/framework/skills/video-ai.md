# Video AI · Dal copy approvato al video

Usa questa skill dentro il vault Copy Genius quando lo studente chiede il brief video, uno storyboard, un campione, una produzione o una revisione. Mantieni il brand e il copy già scelti nella sessione. Se ci sono più versioni plausibili del copy, fai scegliere il file. Se lo studente chiede soltanto il brief, consegnalo prima di avviare generazioni.

## Aprire o riprendere il progetto

Lavora in `brands/<brand>/progetti-video/<nome-video>/` nel vault, oppure nel progetto già indicato dallo studente. Il framework può essere aggiornato. Salva i materiali, i piani e le revisioni nel progetto del brand. Per riprendere un lavoro leggi il brief compilato, l’ultima timeline e il registro delle revisioni.

Copia il [brief guidato](video-ai/brief-video.md) in `brief/brief-video.md`. Compilalo tu, usando il copy approvato e i materiali disponibili. Chiedi una scelta creativa per volta. Per chi parte da zero basta iniziare da «Quale scena riesci già a vedere mentre ascolti queste parole?». Se ci sono reference video, usa la [guida agli strumenti](video-ai/produzione.md) per salvarle ed estrarre fotogrammi con i tempi. Leggi la sequenza, individua i tagli e ricava le regole da ripetere. Per scelte musicali o suoni descrivi ciò che hai effettivamente potuto ascoltare. Se manca l’accesso all’audio, chiedi allo studente l’indicazione sonora.

## Dallo storyboard alla produzione

1. **Prepara l’intero storyboard.** Mantieni distinte battuta, voce, azione visiva, scritte aggiuntive, sottotitoli, musica, effetti ed editing. Ogni scena ha un ID stabile. Per le riprese reali usa il file fornito. Per un avatar opzionale puoi importare la clip parlata da Higgsfield o HeyGen. Per un’inquadratura con più elementi usa come sorgente una clip già composta o genera l’intera interazione su Higgsfield.
2. **Scegli il percorso per ciascun elemento.** Higgsfield crea una scena dal testo oppure anima un’immagine guida. Per la voce, riusa la registrazione oppure scegli una voce italiana di libreria ElevenLabs. Il montatore gestisce filmati, immagini ferme, tracce voce, titoli, evidenziazioni, sottotitoli, musica ed effetti. Collega a ogni scena le regole di stile e i materiali che deve riutilizzare.
3. **Traduci le decisioni in un piano.** Scrivi `brief/scene.json` usando la [guida operativa](video-ai/produzione.md) e il [piano di esempio](video-ai/example-plan.json). Gli input locali sono relativi al progetto. Prepara la voce registrata per scena, oppure ritaglia l’audio integrale alle pause con FFmpeg conservando l’originale. Indica i materiali ancora da ricevere. Esegui il controllo locale del piano prima di una richiesta ai servizi.
4. **Prova il pezzo delicato.** Una frase è sufficiente se si deve scegliere la voce. Per la demo del foglio di pianificazione serve anche controllare che la grafica del foglio resti stabile. Presenta il percorso del campione. Se lo studente vuole una correzione, cambia l’input pertinente e ripeti il campione. Quando ti chiede esplicitamente di produrre il campione, quella richiesta vale per il campione; la produzione completa parte con il via al lotto.
5. **Consegna l’MP4 completo.** Dopo il via esegui la produzione e attendi l’esito. Il CLI conserva gli elementi riusciti e rende riutilizzabile il campione approvato. Riporta la versione effettiva, il percorso e gli eventuali difetti osservati. Per un servizio non collegato identifica il task preciso e l’input che occorre ricevere.
6. **Correggi per ID.** Conserva il copy e i materiali approvati. Cambia nel piano soltanto i parametri che la correzione richiede. Riesporta con una nota di revisione. Verifica con audio e in muto il copy, i tagli, la leggibilità e il mix. Su approvazione scrivi in `revisioni.md` il nome esatto dell’MP4 definitivo in `versioni/`.

## Esempio per CertifiClaude

Quattro scene generate su Higgsfield. Nella prima si vede una scrivania piena di fogli. Nella seconda si chiude il portatile. Nella terza la voce dice «Scrivi una priorità, l’orario di inizio e la prima azione» mentre compaiono tre evidenziazioni sul foglio e un tocco di matita sull’ultimo campo. Una quarta inquadratura accompagna la frase conclusiva. Una sola voce prosegue fuori campo. Per mantenere la continuità, usa la stessa immagine guida della scrivania o un fotogramma approvato quando l’oggetto torna in scena.
