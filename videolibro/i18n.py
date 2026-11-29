"""Lightweight Italiano / English localization dictionary for VideoLibro Studio."""

from __future__ import annotations

TRANSLATIONS: dict[str, dict[str, str]] = {
    "it": {
        "window_title": "VideoLibro Studio — Manoscritti in Cinema per TV",
        "tb_import": "📄 Importa Manoscritto (.docx / .txt)",
        "tb_demo": "✨ Carica Demo",
        "tb_open": "📂 Apri (.vlibro)",
        "tb_save": "💾 Salva",
        "tb_tts_all": "🎙️ Genera Voci TTS",
        "tb_export": "🎬 Esporta VideoLibro (TV)",
        "tb_help": "❓ Guida",
        "left_header": "📚 Capitoli e Scene del Manoscritto",
        "btn_add_ch": "+ Capitolo",
        "btn_add_sc": "+ Scena",
        "btn_del": "Elimina",
        "btn_up": "↑",
        "btn_down": "↓",
        "btn_merge": "Unisci scene",
        "btn_multi": "Selezione multipla",
        "btn_multi_done": "Fine selezione",
        "update_available": "⬆ Aggiornamento {version} disponibile",
        "update_tooltip": "Apri la pagina GitHub per scaricare l'aggiornamento",
        "tip_up": "Sposta il capitolo o la scena selezionata in alto",
        "tip_down": "Sposta il capitolo o la scena selezionata in basso",
        "preview_hdr": "📺 Anteprima TV 16:9",
        "preview_scene": "📺 Anteprima TV 16:9 — {ch} • Scena {num}",
        "preview_cover": "📺 Anteprima TV 16:9 — Copertina: {ch}",
        "btn_test_play": "▶ Test Completo",
        "btn_test_stop": "⏹ Stop",
        "btn_listen": "🔊 Ascolta Scena (TTS)",
        "btn_regen_tts": "Rigenera TTS",
        "btn_clear_tts": "Rimuovi TTS",
        "btn_clear_audio": "Rimuovi",
        "chapter_audio_fallback": "Usa musica globale del libro se non c'è una musica di capitolo",
        "tab_scene": "Scena & Media",
        "tab_chapter": "Capitolo & Musica",
        "tab_settings": "Voce & Stile TV",
        "lbl_scene_text": "Testo proiettato su TV:",
        "lbl_scene_media": "Media Scena:",
        "btn_browse": "Sfoglia...",
        "chk_use_ch_media": "Usa media del Capitolo",
        "btn_extend_media": "Estendi media…",
        "tip_extend_media": "Scegli se applicare il media alla scena successiva, a un numero di scene, al capitolo o a tutto il libro",
        "lbl_ken_burns": "Movimento (Ken Burns):",
        "lbl_image_zoom": "Zoom immagine:",
        "lbl_image_x": "Posizione orizzontale:",
        "lbl_image_y": "Posizione verticale:",
        "lbl_pause": "Pausa finale (sec):",
        "lbl_ch_title": "Titolo Capitolo:",
        "lbl_ch_sub": "Sottotitolo:",
        "chk_title_card": "Mostra copertina capitolo",
        "lbl_ch_media": "Sfondo Capitolo:",
        "btn_ch_media": "Immagine/Video...",
        "lbl_preset_bg": "Sfondo Predefinito:",
        "btn_apply_bg_all": "Applica a tutto il libro",
        "lbl_ch_audio": "Musica Sottofondo:",
        "btn_ch_audio": "Audio/Musica...",
        "lbl_ch_vol": "Volume Sottofondo:",
        "scene_audio_auto": "Automatico: abbassa con la voce",
        "lbl_book_title": "Titolo Libro:",
        "lbl_book_author": "Autore:",
        "lbl_voice": "Voce Narrante:",
        "lbl_tts_engine": "Motore TTS:",
        "lbl_tv_style": "Stile Testo TV:",
        "lbl_font_family": "Carattere (Font):",
        "lbl_font_variant": "Stile Carattere:",
        "lbl_font_size": "Dimensione Testo:",
        "lbl_res": "Risoluzione MP4:",
        "chk_ducking": "Auto-Ducking (abbassa musica quando parla)",
        "tl_group": "Timeline VideoLibro (Capitoli • Testo • Media • Audio)",
        "tl_dur": "Durata Totale: {mm:02d}:{ss:02d}  ({n} blocchi)",
        "tl_track_chapters": "CAPITOLI",
        "tl_track_scenes": "SCENE / TESTO",
        "tl_track_media": "MEDIA (IMG/VID)",
        "tl_track_audio": "AUDIO / BGM",
        "ready": "Pronto.",
        "demo_loaded": "Progetto demo 'Il Manoscritto di Pietra' caricato.",
        "help_title": "Guida d'uso — VideoLibro Studio",
        "help_close": "Chiudi",
        "help_html": """
            <div style="font-family:'Segoe UI'; color:#E8ECF4; line-height:1.55;">
              <h2 style="color:#E0B46A; margin-bottom:4px;">🎬 VideoLibro Studio</h2>
              <p style="margin-top:0; color:#D8C39A;">
                <b>Ideato da <a href="mailto:lucoradev@outlook.it" style="color:#E0B46A;">Luca Corallo</a></b> — Da una passione per i manoscritti, per trasformare le storie scritte in VideoLibri da leggere, ascoltare e guardare in TV come un film.
              </p>
              <hr style="border:1px solid #2A3244;" />
              <h3 style="color:#E0B46A;">Guida rapida d'uso</h3>
              <ol>
                <li><b>Importa un manoscritto</b>: clicca su <i>Importa Manoscritto (.docx / .txt)</i>. Puoi far rilevare i capitoli automaticamente dai titoli oppure gestirli a mano con <i>+ Capitolo</i> e <i>+ Scena</i>.</li>
                <li><b>Scegli sfondi e musica</b>: nella scheda <i>Capitolo &amp; Musica</i> imposta lo sfondo principale e la musica di sottofondo con il relativo volume. In <i>Scena &amp; Media</i> puoi personalizzare una singola scena e usare <b>Estendi alle successive</b> per applicare la stessa immagine/video alle scene seguenti.</li>
                <li><b>Personalizza voce e stile TV</b>: nella scheda <i>Voce &amp; Stile TV</i> scegli la voce narrante TTS, lo stile, il <b>carattere</b>, lo <b>stile</b> e la dimensione del testo.</li>
                <li><b>Testa senza attendere il rendering</b>: clicca <b>▶ Test Completo</b> per vedere l'anteprima animata dall'inizio con voce e musica direttamente nella finestra TV.</li>
                <li><b>Esporta per la TV</b>: clicca <b>🎬 Esporta VideoLibro MP4 (TV)</b> per generare il file MP4 Full HD pronto per chiavetta USB o Smart TV.</li>
              </ol>
            </div>
        """,
    },
    "en": {
        "window_title": "VideoLibro Studio — Manuscripts to Cinema for TV",
        "tb_import": "📄 Import Manuscript (.docx / .txt)",
        "tb_demo": "✨ Load Demo",
        "tb_open": "📂 Open (.vlibro)",
        "tb_save": "💾 Save",
        "tb_tts_all": "🎙️ Generate All TTS",
        "tb_export": "🎬 Export VideoBook (TV)",
        "tb_help": "❓ Help",
        "left_header": "📚 Manuscript Chapters & Scenes",
        "btn_add_ch": "+ Chapter",
        "btn_add_sc": "+ Scene",
        "btn_del": "Delete",
        "btn_up": "↑",
        "btn_down": "↓",
        "btn_merge": "Merge scenes",
        "btn_multi": "Multi-select",
        "btn_multi_done": "Done selecting",
        "update_available": "⬆ Update {version} available",
        "update_tooltip": "Open GitHub to download the update",
        "tip_up": "Move the selected chapter or scene up",
        "tip_down": "Move the selected chapter or scene down",
        "preview_hdr": "📺 TV 16:9 Live Preview",
        "preview_scene": "📺 TV 16:9 Preview — {ch} • Scene {num}",
        "preview_cover": "📺 TV 16:9 Preview — Cover: {ch}",
        "btn_test_play": "▶ Full Test",
        "btn_test_stop": "⏹ Stop",
        "btn_listen": "🔊 Listen Scene (TTS)",
        "btn_regen_tts": "Regenerate TTS",
        "btn_clear_tts": "Remove TTS",
        "btn_clear_audio": "Clear",
        "chapter_audio_fallback": "Use global book music when no chapter track is set",
        "tab_scene": "Scene & Media",
        "tab_chapter": "Chapter & Music",
        "tab_settings": "Voice & TV Style",
        "lbl_scene_text": "Text projected on TV:",
        "lbl_scene_media": "Scene Media:",
        "btn_browse": "Browse...",
        "chk_use_ch_media": "Use Chapter media",
        "btn_extend_media": "Extend media…",
        "tip_extend_media": "Choose the next scene, a number of scenes, the chapter, or the whole book",
        "lbl_ken_burns": "Motion (Ken Burns):",
        "lbl_image_zoom": "Image zoom:",
        "lbl_image_x": "Horizontal position:",
        "lbl_image_y": "Vertical position:",
        "lbl_pause": "End pause (sec):",
        "lbl_ch_title": "Chapter Title:",
        "lbl_ch_sub": "Subtitle:",
        "chk_title_card": "Show chapter cover card",
        "lbl_ch_media": "Chapter Background:",
        "btn_ch_media": "Image/Video...",
        "lbl_preset_bg": "Preset Background:",
        "btn_apply_bg_all": "Apply to whole book",
        "lbl_ch_audio": "Background Music:",
        "btn_ch_audio": "Audio/Music...",
        "lbl_ch_vol": "Background Volume:",
        "scene_audio_auto": "Automatic: lower while speaking",
        "lbl_book_title": "Book Title:",
        "lbl_book_author": "Author:",
        "lbl_voice": "Narrator Voice:",
        "lbl_tts_engine": "TTS Engine:",
        "lbl_tv_style": "TV Text Style:",
        "lbl_font_family": "Font Family:",
        "lbl_font_variant": "Font Style:",
        "lbl_font_size": "Text Size:",
        "lbl_res": "MP4 Resolution:",
        "chk_ducking": "Auto-Ducking (lower music while speaking)",
        "tl_group": "VideoBook Timeline (Chapters • Text • Media • Audio)",
        "tl_dur": "Total Duration: {mm:02d}:{ss:02d}  ({n} blocks)",
        "tl_track_chapters": "CHAPTERS",
        "tl_track_scenes": "SCENES / TEXT",
        "tl_track_media": "MEDIA (IMG/VID)",
        "tl_track_audio": "AUDIO / BGM",
        "ready": "Ready.",
        "demo_loaded": "Demo project 'Il Manoscritto di Pietra' loaded.",
        "help_title": "User Guide — VideoLibro Studio",
        "help_close": "Close",
        "help_html": """
            <div style="font-family:'Segoe UI'; color:#E8ECF4; line-height:1.55;">
              <h2 style="color:#E0B46A; margin-bottom:4px;">🎬 VideoLibro Studio</h2>
              <p style="margin-top:0; color:#D8C39A;">
                <b>Created by <a href="mailto:lucoradev@outlook.it" style="color:#E0B46A;">Luca Corallo</a></b> — Born from a passion for manuscripts, to turn written stories into VideoBooks you can read, listen to, and watch on TV like a movie.
              </p>
              <hr style="border:1px solid #2A3244;" />
              <h3 style="color:#E0B46A;">Quick User Guide</h3>
              <ol>
                <li><b>Import a manuscript</b>: click <i>Import Manuscript (.docx / .txt)</i>. Chapters can be detected automatically from headings or managed manually with <i>+ Chapter</i> and <i>+ Scene</i>.</li>
                <li><b>Pick backgrounds &amp; music</b>: in <i>Chapter &amp; Music</i>, set the default background and music volume. In <i>Scene &amp; Media</i>, customize any scene and click <b>Extend to next scenes</b> to propagate its media forward.</li>
                <li><b>Customize voice &amp; TV style</b>: in <i>Voice &amp; TV Style</i>, pick the TTS voice, visual style, <b>font family</b>, <b>font style</b>, and text size.</li>
                <li><b>Test without rendering</b>: click <b>▶ Full Test</b> to preview the entire VideoBook from the start with narration and music right inside the TV window.</li>
                <li><b>Export for TV</b>: click <b>🎬 Export VideoBook MP4 (TV)</b> to render a Full HD MP4 file ready for USB drives or Smart TVs.</li>
              </ol>
            </div>
        """,
    },
}


def tr(lang: str, key: str, **kwargs) -> str:
    """Return translated string for 'it' or 'en' with optional format args."""
    table = TRANSLATIONS.get(lang, TRANSLATIONS["it"])
    text = table.get(key, TRANSLATIONS["it"].get(key, key))
    return text.format(**kwargs) if kwargs else text
