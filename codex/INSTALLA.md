# Copy Genius e Video AI in Codex

Se usi già il vault didattico 1.3.0 o successivo, in Codex puoi richiamare `$copy-genius` e chiedere di produrre un video dal copy approvato. Con la procedura qui sotto puoi anche avviare direttamente `$video-ai`. Claude Code e Codex usano lo stesso vault e gli stessi progetti. Questo flusso funziona anche su un computer con il solo Codex.

## Procedura per Codex

1. Per installare o aggiornare, clona il repository pubblico `https://github.com/copynerdai/copy-genius-certificlaude.git` in `~/.copynerd/copy-genius-certificlaude/`. Se esiste già un checkout ufficiale usato da questa installazione, aggiorna quello con `git pull --ff-only`. Controlla che l’origine corrisponda al repository del corso.
2. Esegui la **Phase 1** di [questo launcher](../plugins/copy-genius/commands/copy-genius.md). Imposta `CLAUDE_PLUGIN_ROOT` al percorso assoluto di `plugins/copy-genius` nel checkout. Usa il blocco POSIX su macOS/Linux e il blocco PowerShell su Windows. Questa fase richiede solo la shell del sistema; installa o aggiorna il framework in `~/Desktop/copy-genius/` e conserva i dati dello studente.
3. Copia [copy-genius/SKILL.md](skills/copy-genius/SKILL.md) e [video-ai/SKILL.md](skills/video-ai/SKILL.md) rispettivamente in `~/.codex/skills/copy-genius/SKILL.md` e `~/.codex/skills/video-ai/SKILL.md`, creando le cartelle se necessario. Se una skill preesistente personalizzata conduce già allo stesso vault, conservala. Se una porta a un altro vault operativo, segnalalo prima di sostituirla.
4. Verifica il file `VERSION`, la presenza di `skills/video-ai.md` e del relativo `video-ai/tools/produce.py` nel vault. Aprendo una nuova conversazione, Codex rende selezionabili le skill. Per provare soltanto il brief usa `$video-ai Guidami nel brief dal copy approvato. Fermati allo storyboard.`

Per l’intero pacchetto Windows, inclusi gli altri strumenti del corso, resta disponibile la [procedura Windows](../INSTALLA-CODEX-WINDOWS.md).
