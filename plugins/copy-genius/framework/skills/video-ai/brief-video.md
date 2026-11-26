# Copy Genius · Brief di produzione video

Copia questo modello in `brief/brief-video.md` nella cartella del progetto. Recupera da Copy Genius il copy approvato e i materiali già scelti. Compila il brief con ciò che hai e chiedi allo studente soltanto le decisioni di regia ancora aperte. Le parentesi quadre indicano i campi da compilare.

## Come guidare lo studente

Lavora in forma di conversazione. Recupera il copy approvato e i materiali presenti, poi apri con una domanda concreta, legata a quel progetto. Se lo studente ha già descritto il video, parti dalla prima scelta che manca. Fai una domanda alla volta, usa la risposta per scegliere la successiva e aggiorna tu il brief.

| Se resta da decidere… | Una domanda possibile |
|---|---|
| L’idea visiva | «Mentre ascolti questo copy, quale momento riesci già a vedere?» |
| La voce fuori campo | «Vuoi registrare il copy con la tua voce o preferisci una voce italiana già pronta di ElevenLabs?» |
| Chi parla e come interagisce | «Hai immaginato te e il personaggio insieme. Chi pronuncia questa battuta e che cosa fa l’altro mentre la ascolta?» |
| Cosa ricavare da un esempio | «In questo passaggio il volto sparisce ma la voce continua sul dettaglio. È questo il cambio che vuoi riprendere, oppure ti interessa soprattutto la luce?» Usa questo tipo di domanda dopo aver esaminato la reference. |
| Un dettaglio di testo o suono | «Quando compare il foglio, vuoi che si legga un’etichetta sul foglio stesso? I sottotitoli della voce sono già previsti.» |
| Una scelta che lo studente vuole delegare | «Per questa frase posso tenere il volto in camera oppure mostrare il disegno mentre continui a parlare. Ti convince una delle due, hai un’altra idea o preferisci che scelga io?» |

Le domande sono esempi da adattare. Se ricevi una reference, occupati tu di download, fotogrammi e prima lettura dello stile. Se lo studente dice «decidi tu», proponi o adotta una soluzione coerente e segnala nello storyboard che si tratta di una tua scelta. Assegna tu gli strumenti collegati in base al risultato richiesto, rispettando eventuali preferenze dello studente.

Appena puoi descrivere ciò che si vede e si sente lungo tutto il copy, presenta lo storyboard completo. Lo studente può correggere una riga in linguaggio naturale. Registra eventuali file da ricevere e mostra quale breve passaggio useresti per il campione. Se la richiesta riguarda la sola preparazione della lezione o del brief, la consegna termina con i documenti.

## 1. Che video vuole realizzare lo studente?

**Progetto** — [nome, cartella di lavoro, riferimento alla versione approvata del copy in Copy Genius]

**Consegna** — [formato del video, lingua, eventuale durata o varianti richieste]

**Descrizione libera dello studente** — [Come immagini questo video? Puoi descrivere una scena, un’interazione, un’atmosfera o il video intero.]

**Modalità scelte** — [ripresa reale con persona che parla in camera, avatar parlante (Higgsfield o HeyGen, se desiderato), voce fuori campo, personaggi AI, mix o altra combinazione]. In un video misto i soggetti possono condividere l’inquadratura, dialogare attraverso tagli alternati o comparire in momenti diversi. Le scene possono includere anche riprese di oggetti o ambienti, immagini ferme o animate, slide e registrazioni dello schermo.

**Voce narrante** — [file della registrazione propria oppure voce di libreria ElevenLabs]. Per ElevenLabs raccogli tono e pronunce desiderate, scegli una voce italiana, annota nome, `voice_id`, modello e impostazioni. Al momento della prova genera una frase del copy. Usa la scelta approvata per tutta la narrazione e conserva i WAV in `produzione/voce/`.

Compila una riga per ciascuna presenza visiva o vocale che ricorre nel video.

| Chi compare o si sente | Identità e materiale di partenza | Come appare o parla | Con chi interagisce e come |
|---|---|---|---|
| [persona reale, avatar, personaggio AI o narratore] | [nome o ID, ripresa, foto guida o personaggio da creare] | [aspetto da mantenere, voce, intonazione] | [a chi si rivolge, gesto, sguardo, risposta, posizione nell’inquadratura] |

## 2. Reference e stile

**Indicazione dello studente** — [descrizione a parole e/o file o link di esempio]. **Cosa interessa della reference** — [l’intero stile, un passaggio preciso, solo il montaggio, solo le immagini, il suono o altro].

**Se c’è un video di riferimento, l’AI lo analizza prima di scrivere lo storyboard.**

1. Se il video è già locale, usa il file e registrane il percorso. Se ricevi un link, scarica il video in `reference/` e verifica di poterlo aprire. Se il download è impedito, chiedi il file o un link accessibile e prosegui sulle parti documentate.
2. Guarda il video e ascolta l’audio. Salva in `reference/<id>/fotogrammi/` uno screenshot per ciascun cambio di scena significativo. Per una transizione, un movimento o una scritta che entra in più tempi, salva anche i fotogrammi che ne mostrano l’evoluzione. Conserva i fotogrammi nella cartella della reference e includi il tempo nel nome, per esempio `reference/ref01/fotogrammi/t000007250ms-0001.jpg`.
3. Registra i passaggi nella tabella. Descrivi il suono dall’ascolto e il ritmo osservando la sequenza. Per ogni caratteristica indica se e come lo studente vuole riprenderla nel proprio video.

| Reference e tempo | Screenshot salvato | Cosa si vede e come cambia | Cosa si sente | Scelta per questo video |
|---|---|---|---|---|
| [file, da… a…] | [percorso relativo] | [inquadratura, luce, colori, movimento, grafica, taglio] | [voce, ambiente, musica, effetti, pause] | [elemento da riprendere e adattamento] |

**Stile concordato** — Compila anche quando lo studente dà solo una descrizione a parole.

| Immagini e luce | Camera e montaggio | Grafica e sottotitoli | Voce, musica e suoni |
|---|---|---|---|
| [resa visiva, palette, ambienti, continuità dei soggetti] | [inquadrature, movimenti, ritmo, transizioni] | [font, colori, aree dedicate e leggibilità] | [tono, atmosfera, livelli relativi, silenzi] |

## 3. Storyboard completo

Una riga descrive un tratto di video che lo studente può immaginare guardando la tabella. Parti dalle parole effettive del copy. Se una stessa frase continua durante un cambio d’immagine, distribuiscila sulle due righe. Per una scena senza parlato scrivi «silenzio» nella prima colonna di contenuto. Se un elemento è assente, usa un trattino.

| Scena | Parlato · parole esatte del copy | Voce · chi parla e come | Scena · cosa si vede e accade | Scritte in sovraimpressione | Sottotitoli del parlato | Musica | Effetti e ambiente | Editing |
|---|---|---|---|---|---|---|---|---|
| S01 | [battuta] | [voce, in campo o fuori campo, intenzione] | [tipo di scena scelto, soggetti, azione, interazione, posizione e camera] | [eventuale testo esatto, dove e quando appare/scompare] | [stile concordato, posizione ed eventuale spostamento] | [brano o indicazione, ingresso/livello] | [suono e gesto a cui sincronizzarlo] | [durata indicativa, taglio o transizione] |

**Esempio di una riga compilata** · Dialogo tra una persona ripresa e un personaggio animato, nella stessa inquadratura.

| Scena | Parlato | Voce | Scena | Scritte in sovraimpressione | Sottotitoli | Musica | Effetti e ambiente | Editing |
|---|---|---|---|---|---|---|---|---|
| S03 | «Questo l’hai disegnato tu?» | La presentatrice in campo, incuriosita. | La presentatrice guarda verso il basso. Sul tavolo, alla sua destra, il personaggio AI solleva il disegno e annuisce. | «Bozzetto 01» in alto a sinistra quando il foglio si alza. | Battuta in basso su due righe, sotto il disegno. | La base prosegue bassa. | Fruscio di carta mentre sale il foglio. | Tieni l’inquadratura fino al cenno del personaggio. |

I sottotitoli seguono tutto il parlato. Le altre scritte possono essere titoli, etichette, numeri o citazioni: per ciascuna scegli spazio e momento di comparsa. Verifica sul fotogramma con più elementi che si leggano sia la scritta sia i sottotitoli e che il soggetto importante resti visibile.

## 4. Strumenti e task di produzione

Usa i servizi già collegati in Copy Genius. Registra qui quelli scelti per questo video. Ogni task produce un materiale oppure una modifica di montaggio. Un materiale condiviso da più scene si prepara una volta e si richiama tramite il suo percorso.

| Task e scene | Cosa produrre o montare | Strumento scelto o ripresa da ricevere | File/reference in ingresso | File prodotto e stato |
|---|---|---|---|---|
| [T01 · S…] | [es. creare il personaggio, animare un gesto, sincronizzare una battuta, comporre due livelli o mixare il suono] | [servizio e modello, editor o persona che fornisce la ripresa] | [file, indicazione di stile o task precedente] | [percorso relativo e stato] |

**Campione** — [cosa provare, file della prova, decisione dello studente]. In un video misto può essere utile provare lo scambio di sguardi fra il frontman e il personaggio nella stessa inquadratura. Se il dubbio riguarda la voce, può bastare una battuta.

**Via alla produzione** — [esito e impostazioni approvate]. Con il via dello studente, produci in un unico lotto gli elementi dello storyboard, rispetta le dipendenze e monta il video completo. Verifica il parlato rispetto al copy, la continuità visiva, la leggibilità delle scritte e il mix. Consegna il primo MP4 da revisionare.

## 5. Dove salvare materiali e versioni

| Cartella nel progetto | Contenuto |
|---|---|
| `brief/` | Brief compilato, storyboard e task con i percorsi effettivi dei file. |
| `reference/` | Una cartella per reference con video, screenshot in `fotogrammi/` e indice dei tempi; immagini guida del progetto. |
| `originali/` | Riprese reali, foto e registrazioni fornite dallo studente. |
| `produzione/` | Materiali creati: immagini, clip, voci, musiche, suoni, grafiche e campioni. Organizzali per tipo e collega ciascuno ai task. |
| `montaggio/` | Timeline modificabili, sottotitoli, mix e istruzioni per riprodurre ogni montaggio. |
| `versioni/` | Tutti gli MP4 completi del video, dal primo montaggio alla versione definitiva. |

**Numerazione automatica.** L’AI salva il primo montaggio come `versioni/nome-video-v1.0.mp4`. A ogni nuova esportazione legge le versioni già presenti per quel video e assegna il progressivo successivo come numero intero: `v1.1`, `v1.2`, …, `v1.9`, `v1.10`. Mantiene tutti gli MP4 precedenti. Un tentativo di export fallito resta fuori dalla serie delle versioni complete.

**Registro del progetto.** In `revisioni.md` annota, per ogni export, nome e percorso, cosa è cambiato, scene interessate e timeline usata. Esempio: «v1.1 · S03 · spostata la scritta “Bozzetto 01” più in alto». Quando lo studente approva, marca la versione esistente come definitiva e riporta il suo percorso. Lo stesso MP4 resta in `versioni/` con il suo nome numerato.
