"""Data models and JSON persistence for VideoLibro Studio."""

from __future__ import annotations

import hashlib
import json
import shutil
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Literal

TextStyleMode = Literal[
    "Libro Cinematografico",
    "Sottotitoli Cinema",
    "Pagina Antica",
    "Minimal Elegante",
    "Notturno Blu",
]
MediaType = Literal["none", "image", "video"]
KenBurnsMode = Literal["zoom_in", "zoom_out", "pan_left", "pan_right", "static"]
TTSEngine = Literal["edge-tts", "kokoro", "offline"]


def _new_id() -> str:
    return uuid.uuid4().hex[:10]


@dataclass
class SceneBlock:
    """A single readable scene/paragraph projected over visual media."""

    id: str = field(default_factory=_new_id)
    text: str = ""
    media_path: str = ""
    media_type: MediaType = "none"
    ken_burns: KenBurnsMode = "zoom_in"
    image_zoom: float = 1.0
    image_x: float = 0.0
    image_y: float = 0.0
    duration_sec: float = 5.0
    pause_after_sec: float = 0.8
    pause_override: bool = False
    tts_audio_path: str = ""
    tts_duration_sec: float = 0.0
    bg_audio_path: str = ""
    bg_audio_enabled: bool | None = None
    bg_audio_volume: float | None = None
    word_timings: list[dict] = field(default_factory=list)
    use_chapter_media: bool = True

    @property
    def effective_duration(self) -> float:
        base = self.tts_duration_sec if self.tts_duration_sec > 0 else self.duration_sec
        return max(2.0, base) + self.pause_after_sec


@dataclass
class Chapter:
    """A book chapter containing ordered scenes and chapter-level defaults."""

    id: str = field(default_factory=_new_id)
    title: str = "Capitolo 1"
    subtitle: str = ""
    show_title_card: bool = True
    title_card_duration: float = 3.5
    default_media_path: str = ""
    default_media_type: MediaType = "none"
    bg_audio_path: str = ""
    bg_audio_enabled: bool = True
    bg_audio_volume: float = 0.22
    scenes: list[SceneBlock] = field(default_factory=list)

    def total_duration(self) -> float:
        total = self.title_card_duration if self.show_title_card else 0.0
        for s in self.scenes:
            total += max(2.0, s.tts_duration_sec if s.tts_duration_sec > 0 else s.duration_sec) + s.pause_after_sec
        return total


@dataclass
class ProjectSettings:
    """Global rendering, typography, and TTS settings for the VideoLibro."""

    resolution: str = "1920x1080"
    fps: int = 30
    tts_engine: TTSEngine = "edge-tts"
    tts_voice: str = "it-IT-DiegoNeural"
    tts_rate: str = "+0%"
    text_style: TextStyleMode = "Libro Cinematografico"
    font_family: str = "Georgia"
    font_variant: str = "Normale"
    font_size: int = 40
    global_bg_audio_path: str = ""
    global_bg_audio_volume: float = 0.20
    auto_ducking: bool = True
    ducking_factor: float = 0.35
    accent_color: str = "#E0B46A"
    karaoke_enabled: bool = False
    bg_fallback_color: str = "#12151E"
    global_pause_sec: float = 0.8

    @property
    def width(self) -> int:
        return int(self.resolution.split("x")[0])

    @property
    def height(self) -> int:
        return int(self.resolution.split("x")[1])


@dataclass
class TimelineEntry:
    """Computed timeline placement for preview and timeline widget rendering."""

    kind: Literal["title_card", "scene"]
    chapter_index: int
    scene_index: int | None
    label: str
    start_sec: float
    duration_sec: float
    media_path: str
    media_type: MediaType
    narration_duration_sec: float
    bg_audio_path: str
    bg_audio_volume: float
    bg_audio_is_scene_override: bool
    bg_audio_combines_global: bool
    has_tts: bool
    pause_sec: float = 0.0

    @property
    def end_sec(self) -> float:
        return self.start_sec + self.duration_sec


@dataclass
class VideoBookProject:
    """Root project container with JSON serialization and timeline calculation."""

    title: str = "Nuovo VideoLibro"
    author: str = "Autore"
    source_file: str = ""
    settings: ProjectSettings = field(default_factory=ProjectSettings)
    chapters: list[Chapter] = field(default_factory=list)

    def compute_timeline(self) -> list[TimelineEntry]:
        """Compute sequential timeline entries across all chapters and scenes."""
        entries: list[TimelineEntry] = []
        cursor = 0.0
        for c_idx, ch in enumerate(self.chapters):
            ch_audio = (
                ch.bg_audio_path
                if ch.bg_audio_path
                else (self.settings.global_bg_audio_path if ch.bg_audio_enabled else "")
            )
            ch_vol = ch.bg_audio_volume if ch.bg_audio_path else self.settings.global_bg_audio_volume

            if ch.show_title_card:
                entries.append(
                    TimelineEntry(
                        kind="title_card",
                        chapter_index=c_idx,
                        scene_index=None,
                        label=ch.title,
                        start_sec=cursor,
                        duration_sec=ch.title_card_duration,
                        media_path=ch.default_media_path,
                        media_type=ch.default_media_type,
                        narration_duration_sec=0.0,
                        bg_audio_path=ch_audio,
                        bg_audio_volume=ch_vol,
                        bg_audio_is_scene_override=False,
                        bg_audio_combines_global=False,
                        has_tts=False,
                    )
                )
                cursor += ch.title_card_duration

            for s_idx, sc in enumerate(ch.scenes):
                media_path = ch.default_media_path if sc.use_chapter_media else sc.media_path
                media_type = ch.default_media_type if sc.use_chapter_media else sc.media_type
                if sc.bg_audio_enabled is False:
                    scene_audio_path = ""
                elif sc.bg_audio_path:
                    scene_audio_path = sc.bg_audio_path
                else:
                    scene_audio_path = ch_audio
                scene_audio_combined = False
                if (
                    sc.bg_audio_path
                    and not ch.bg_audio_path
                    and self.settings.global_bg_audio_path
                    and ch.bg_audio_enabled
                ):
                    scene_audio_path = f"{self.settings.global_bg_audio_path}\0{sc.bg_audio_path}"
                    scene_audio_combined = True
                scene_audio_volume = (
                    sc.bg_audio_volume
                    if sc.bg_audio_volume is not None
                    else (
                        (sc.bg_audio_volume if sc.bg_audio_path and sc.bg_audio_volume is not None
                         else ch.bg_audio_volume if ch.bg_audio_path else self.settings.global_bg_audio_volume)
                        if scene_audio_path
                        else 0.0
                    )
                )
                pause = sc.pause_after_sec if sc.pause_override else self.settings.global_pause_sec
                dur = max(2.0, sc.tts_duration_sec if sc.tts_duration_sec > 0 else sc.duration_sec) + pause
                preview_txt = sc.text.strip().replace("\n", " ")
                if len(preview_txt) > 36:
                    preview_txt = preview_txt[:33] + "..."
                entries.append(
                    TimelineEntry(
                        kind="scene",
                        chapter_index=c_idx,
                        scene_index=s_idx,
                        label=preview_txt or f"Scena {s_idx + 1}",
                        start_sec=cursor,
                        duration_sec=dur,
                        media_path=media_path,
                        media_type=media_type,
                        narration_duration_sec=max(2.0, sc.tts_duration_sec if sc.tts_duration_sec > 0 else sc.duration_sec),
                        bg_audio_path=scene_audio_path,
                        bg_audio_volume=scene_audio_volume,
                        bg_audio_is_scene_override=bool(sc.bg_audio_path or sc.bg_audio_enabled is False),
                        bg_audio_combines_global=scene_audio_combined,
                        has_tts=bool(sc.tts_audio_path),
                        pause_sec=pause,
                    )
                )
                cursor += dur
        return entries

    def total_duration(self) -> float:
        return sum(
            (ch.title_card_duration if ch.show_title_card else 0.0)
            + sum(
                max(2.0, sc.tts_duration_sec if sc.tts_duration_sec > 0 else sc.duration_sec)
                + (sc.pause_after_sec if sc.pause_override else self.settings.global_pause_sec)
                for sc in ch.scenes
            )
            for ch in self.chapters
        )

    @staticmethod
    def _localize_media_path(
        raw_path: str,
        media_dir: Path,
        copied_cache: dict[Path, Path],
    ) -> str:
        """Copy an external media file into the project's local media folder and return its path."""
        if not raw_path:
            return ""
        src = Path(raw_path)
        if not src.is_file():
            return raw_path
        resolved_src = src.resolve()
        if resolved_src in copied_cache:
            return str(copied_cache[resolved_src])
        resolved_media_dir = media_dir.resolve()
        if resolved_src.parent == resolved_media_dir:
            copied_cache[resolved_src] = src
            return str(src)

        media_dir.mkdir(parents=True, exist_ok=True)
        dest = media_dir / src.name
        if dest.exists():
            # Disambiguate if a different file with the same name already exists
            short_hash = hashlib.sha1(str(resolved_src).encode("utf-8")).hexdigest()[:6]
            dest = media_dir / f"{src.stem}_{short_hash}{src.suffix}"
        if not dest.exists():
            shutil.copy2(src, dest)
        copied_cache[resolved_src] = dest
        return str(dest)

    def package_media(self, project_file: str | Path) -> Path:
        """Copy all referenced media files into `<stem>_media` next to the .vlibro file."""
        p = Path(project_file)
        media_dir = p.parent / f"{p.stem}_media"
        copied_cache: dict[Path, Path] = {}
        self.settings.global_bg_audio_path = self._localize_media_path(
            self.settings.global_bg_audio_path, media_dir, copied_cache
        )
        for ch in self.chapters:
            ch.default_media_path = self._localize_media_path(
                ch.default_media_path, media_dir, copied_cache
            )
            ch.bg_audio_path = self._localize_media_path(
                ch.bg_audio_path, media_dir, copied_cache
            )
            for sc in ch.scenes:
                sc.media_path = self._localize_media_path(
                    sc.media_path, media_dir, copied_cache
                )
                sc.bg_audio_path = self._localize_media_path(
                    sc.bg_audio_path, media_dir, copied_cache
                )
                sc.tts_audio_path = self._localize_media_path(
                    sc.tts_audio_path, media_dir, copied_cache
                )
        return media_dir

    def save(self, path: str | Path) -> None:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        self.package_media(p)
        with p.open("w", encoding="utf-8") as f:
            json.dump(asdict(self), f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, path: str | Path) -> "VideoBookProject":
        with Path(path).open("r", encoding="utf-8") as f:
            raw = json.load(f)
        settings_raw = raw.get("settings", {})
        settings_fields = ProjectSettings.__dataclass_fields__
        settings = ProjectSettings(**{k: v for k, v in settings_raw.items() if k in settings_fields})
        chapters: list[Chapter] = []
        for ch_raw in raw.get("chapters", []):
            scene_fields = SceneBlock.__dataclass_fields__
            scenes = [SceneBlock(**{k: v for k, v in s.items() if k in scene_fields}) for s in ch_raw.get("scenes", [])]
            ch_data = {k: v for k, v in ch_raw.items() if k != "scenes"}
            chapters.append(Chapter(**ch_data, scenes=scenes))
        return cls(
            title=raw.get("title", "VideoLibro"),
            author=raw.get("author", "Autore"),
            source_file=raw.get("source_file", ""),
            settings=settings,
            chapters=chapters,
        )
