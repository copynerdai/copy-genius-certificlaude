# Video AI · Guida operativa per Copy Genius

Il brief, lo storyboard e i materiali sono dello studente. Sostituisci nei comandi i percorsi con quelli effettivi. Esegui gli strumenti dalla cartella `skills/video-ai/` del vault e usa lo stesso interprete Python per tutte le fasi. Mantieni le credenziali nel file privato `secrets.env` già usato dallo studente, esterno ai progetti condivisi; comunica solo il nome delle variabili mancanti.

## Prima esecuzione

Usa Python 3.10 o successivo con FFmpeg e ffprobe nel PATH. Installa Pillow e python-dotenv da `requirements.txt` in un ambiente Python sul computer dello studente. Per i sottotitoli con tempi ricavati dalla voce installa anche `faster-whisper`; Python 3.11 o 3.12 è una scelta pratica per le dipendenze audio. Alla prima trascrizione il modello locale viene scaricato. Puoi impostare `COPYGENIUS_WHISPER_MODEL` al percorso di un modello CTranslate2 locale. Per i link di reference serve `yt-dlp`; per i video già sul computer basta FFmpeg.

Dal virtualenv attivo questo comando installa le dipendenze del montatore e dei provider.

```sh
python -m pip install -r requirements.txt
```

Questo comando aggiunge i due strumenti facoltativi per l’allineamento al parlato e le reference da link.

```sh
python -m pip install faster-whisper yt-dlp
```

## Collegamenti e tipi di scena

| Scelta | Materiali e impostazioni |
|---|---|
| Higgsfield da testo | `HF_KEY` contiene l’intera credenziale API `ID:SEGRETO`. Usare un endpoint text-to-video e descrivere azione, camera e stile. Il saldo API è distinto da quello del sito. [Guida Higgsfield](https://open.higgsfield.ai/quick-start) |
| Higgsfield da immagine | Stessa chiave. Scegliere un endpoint image-to-video, indicare `image` relativa al progetto e descrivere il movimento. Usare una foto o un fotogramma approvato per i dettagli ricorrenti. |
| Extra visivi | Si possono importare clip di un frontman reale, avatar già esportati o immagini del prodotto. Il renderer può evidenziare una zona della slide, inserire sovraimpressioni e mostrare una foto per la durata della battuta. |
| Voce registrata | Ogni scena usa un file audio locale. Per una ripresa con parlato originale si può conservare la traccia della clip. |
| Voce pronta ElevenLabs | `ELEVENLABS_API_KEY`. Nella Voice Library scegliere e aggiungere all’account una voce italiana. Recuperare il suo ID, verificare una battuta e riusare voce e modello per tutte le scene. Per una voce di libreria via API occorre un piano abilitato. [Guida alle voci](https://elevenlabs.io/docs/overview/capabilities/voices) |

## Reference

Questo comando salva il filmato, il primo fotogramma, i cambi di scena visivamente significativi, i fotogrammi aggiuntivi richiesti e il loro indice temporale. Per una reference già locale indica il suo percorso al posto del link.

```sh
python tools/reference.py --project "/percorso/progetto" --source "https://esempio.it/reference" --name ref01 --at 2.5
```

I risultati sono in `reference/ref01/`. La soglia di stacco si regola con `--threshold`. Per una dissolvenza leggera o una scritta che appare gradualmente indica anche i secondi da catturare. Se un sito impedisce il download, chiedi un file accessibile. Per la fase creativa apri i fotogrammi in sequenza e annota nel brief le proprietà che lo studente vuole riprendere.

## Piano di produzione

Il file attivo è `brief/scene.json`. Parti dall’[esempio](example-plan.json), sostituisci file, scene e copy e controlla ogni asset. Una voce lunga si può dividere alle pause; per una scena muta usa testo vuoto. Se la durata della scena non è esplicita, la narrazione può determinarla. Monta i materiali sulla durata reale del parlato.

- Per creare una clip da testo imposta `video` a `{"type":"generate","model":"bytedance/seedance-2.0/text-to-video","prompt":"Top-down view of a pale wooden desk. The camera slowly moves closer to the blank planner.","duration":5,"aspect_ratio":"9:16"}`.
- Per animare la foto imposta `model` a `bytedance/seedance-2.0/image-to-video` oppure `kling-video/v3.0/std/image-to-video` e aggiungi `"image":"originali/foglio.png"`. La foto iniziale deve avere il formato previsto dal modello.
- Per generare il parlato usa `"audio":{"type":"tts","id":"ID_DELLA_VOCE","model":"eleven_multilingual_v2"}`. Il testo da leggere è il campo `text` della scena. Per usare un WAV esistente imposta `"audio":{"type":"file","file":"originali/S01.wav"}`.
- Il piano può contenere sovraimpressioni e sottotitoli distinti, colori in formato `#RRGGBB`, rettangoli di evidenziazione, musica ed effetti. Inserisci i tempi in secondi dall’inizio della scena. Per il parlato scegli `"style":{"caption_timing":"speech"}` oppure fornisci `captions` con parole esatte e tempi già verificati. Per il riconoscimento della voce la lingua predefinita è l’italiano. Per altre lingue imposta per esempio `"language":"en"` a livello di piano. Il metodo proporzionale serve per le anteprime.

**Dal brief ai file.** Usa il nome del parlante per selezionare la sorgente audio o il relativo ID ElevenLabs. Inserisci in `text` solo le parole pronunciate. Per un dialogo sintetico crea un segmento per cambio di voce (per esempio S03a e S03b). Riusa la stessa ripresa quando entrambi restano in campo. Se l’immagine cambia durante una battuta, conserva la continuità del parlato dividendo il materiale nei punti di montaggio.

**Solo montaggio di un talking head.** Parti dalla registrazione nel progetto, individua le battute e usa lo stesso file con intervalli distinti. Questo frammento del piano usa tre secondi dal secondo 12, conserva la voce della ripresa e permette al montatore di allineare i sottotitoli al tratto scelto:

```json
{"id":"S02","text":"Guarda il primo campo.","video":{"type":"file","file":"originali/intervento.mp4","start":12},"audio":{"type":"none"},"duration":3}
```

Prova il tratto con il comando di campionamento video. Per sola voce su ripresa già parlata, ascolta il girato o estrai il relativo intervallo audio. Per un inserto con voce continua, estrai dal girato la porzione di parlato e assegnala come audio locale all’inserto. In un progetto interamente locale i comandi di campionamento e montaggio lavorano con i file del progetto.

**Esempio di editing.** Alla scena che mostra il foglio puoi aggiungere i campi qui sotto. I valori spaziali del rettangolo sono frazioni dell’inquadratura. Regola i secondi sulla voce approvata per far entrare il riquadro e il suono sulla stessa parola.

```json
{
  "overlays": [{"text":"Il piano di domani","position":"top","start":0,"end":1.2}],
  "highlights": [{"x":0.12,"y":0.32,"w":0.76,"h":0.11,"color":"#FF963D","start":1.2,"end":2.4}],
  "effects": [{"file":"originali/matita.wav","at":1.2,"volume":0.7}]
}
```

Per un’unica base su tutto il filmato usa a livello di piano `"music":{"file":"originali/base.wav","volume":0.10,"fade_out":0.35}`. Il materiale visivo originale può essere accorciato con `video.start`. L’audio della clip è muto in presenza di una voce separata, altrimenti è mantenuto: `video.volume` consente di cambiarne il livello. Per la lingua e lo stile del brand si possono impostare in `style` i colori `caption_color`, `overlay_color`, `outline_color`, il font relativo al progetto `font_file`, le dimensioni `caption_size` e `overlay_size` in pixel, e `fit` a `contain` o `cover`.

## Esecuzione

Questo comando controlla il piano, i materiali locali e i prerequisiti prima della produzione.

```sh
python tools/produce.py check --project "/percorso/progetto"
```

Questo comando mostra le voci disponibili nell’account ElevenLabs.

```sh
python tools/produce.py voices --env-file "/percorso/privato/secrets.env"
```

Questo comando genera il campione della scena scelta. Per ascoltare solo la voce aggiungi `--voice-only`.

```sh
python tools/produce.py sample --project "/percorso/progetto" --scene S03 --env-file "/percorso/privato/secrets.env"
```

Questo comando avvia la produzione completa una volta ricevuto il via al lotto. Il percorso delle credenziali è necessario per i provider esterni se le chiavi non sono già disponibili nell’ambiente.

```sh
python tools/produce.py run --project "/percorso/progetto" --approved --env-file "/percorso/privato/secrets.env"
```

Dopo una correzione nel piano, questo comando salva la revisione e la relativa nota. In una produzione con servizi esterni passa anche lo stesso `--env-file`.

```sh
python tools/produce.py run --project "/percorso/progetto" --approved --note "S03: anticipata la comparsa del terzo campo"
```

Al termine trovi l’MP4 in `versioni/`, la timeline in `montaggio/` e lo storico in `revisioni.md`. Per riprendere un lotto interrotto usa lo stesso progetto e piano. Se chiedi un’altra interpretazione di una sola generazione con identico prompt, incrementa il campo `take` nel blocco video o audio interessato. Conserva un unico file finale già numerato segnalandolo nel registro.
