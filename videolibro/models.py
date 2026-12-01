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
    transition: str = "fade"
    transition_duration_sec: float = 0.6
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
class TimelineAudioClip:
    """A trimmed background-audio clip placed on the project timeline."""

    path: str
    start_sec: float
    duration_sec: float
    source_duration_sec: float
    source_start_sec: float = 0.0
    volume: float = 0.35
    id: str = field(default_factory=_new_id)
    loop: bool = False

    @property
    def end_sec(self) -> float:
        return self.start_sec + self.duration_sec

    def split_at(self, position_sec: float) -> "TimelineAudioClip | None":
        """Split this clip at a timeline position and return the new right-hand clip."""
        if not self.start_sec + 0.25 <= position_sec <= self.end_sec - 0.25:
            return None
        right_clip = TimelineAudioClip(
            path=self.path,
            start_sec=position_sec,
            duration_sec=self.end_sec - position_sec,
            source_duration_sec=self.source_duration_sec,
            source_start_sec=self.source_start_sec + position_sec - self.start_sec,
            volume=self.volume,
            loop=self.loop,
        )
        self.duration_sec = position_sec - self.start_sec
        return right_clip


@dataclass
class VideoBookProject:
    """Root project container with JSON serialization and timeline calculation."""

    title: str = "Nuovo VideoLibro"
    author: str = "Autore"
    source_file: str = ""
    settings: ProjectSettings = field(default_factory=ProjectSettings)
    chapters: list[Chapter] = field(default_factory=list)
    audio_clips: list[TimelineAudioClip] = field(default_factory=list)

    def compute_timeline(self) -> list[TimelineEntry]:
        """Compute scene and chapter entries; music is edited on the audio lane only."""
        entries: list[TimelineEntry] = []
        cursor = 0.0
        for c_idx, ch in enumerate(self.chapters):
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
                        bg_audio_path="",
                        bg_audio_volume=0.0,
                        bg_audio_is_scene_override=False,
                        bg_audio_combines_global=False,
                        has_tts=False,
                    )
                )
                cursor += ch.title_card_duration

            for s_idx, sc in enumerate(ch.scenes):
                media_path = ch.default_media_path if sc.use_chapter_media else sc.media_path
                media_type = ch.default_media_type if sc.use_chapter_media else sc.media_type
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
                        bg_audio_path="",
                        bg_audio_volume=0.0,
                        bg_audio_is_scene_override=False,
                        bg_audio_combines_global=False,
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
        for clip in self.audio_clips:
            clip.path = self._localize_media_path(clip.path, media_dir, copied_cache)
        return media_dir

    def save(self, path: str | Path) -> None:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        media_dir = self.package_media(p)
        # Store packaged paths relative to the project file so a moved project
        # folder stays self-contained. In-memory paths remain absolute for the UI.
        def packaged_path(value: str) -> str:
            if not value:
                return ""
            candidate = Path(value)
            try:
                return candidate.resolve().relative_to(p.parent.resolve()).as_posix()
            except (OSError, ValueError):
                return value

        data = asdict(self)
        data["settings"]["global_bg_audio_path"] = packaged_path(self.settings.global_bg_audio_path)
        for chapter_data, chapter in zip(data["chapters"], self.chapters):
            chapter_data["default_media_path"] = packaged_path(chapter.default_media_path)
            chapter_data["bg_audio_path"] = packaged_path(chapter.bg_audio_path)
            for scene_data, scene in zip(chapter_data["scenes"], chapter.scenes):
                scene_data["media_path"] = packaged_path(scene.media_path)
                scene_data["bg_audio_path"] = packaged_path(scene.bg_audio_path)
                scene_data["tts_audio_path"] = packaged_path(scene.tts_audio_path)
        for clip_data, clip in zip(data["audio_clips"], self.audio_clips):
            clip_data["path"] = packaged_path(clip.path)
        with p.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, path: str | Path) -> "VideoBookProject":
        project_path = Path(path)
        with project_path.open("r", encoding="utf-8") as f:
            raw = json.load(f)

        def resolve_media(value: str) -> str:
            if not value:
                return ""
            media_path = Path(value)
            if media_path.is_absolute():
                return value
            candidate = project_path.parent / media_path
            return str(candidate.resolve()) if candidate.exists() else value

        settings_raw = raw.get("settings", {})
        if settings_raw.get("global_bg_audio_path"):
            settings_raw = dict(settings_raw)
            settings_raw["global_bg_audio_path"] = resolve_media(settings_raw["global_bg_audio_path"])
        settings_fields = ProjectSettings.__dataclass_fields__
        settings = ProjectSettings(**{k: v for k, v in settings_raw.items() if k in settings_fields})
        audio_clips = [
            TimelineAudioClip(**{k: v for k, v in clip.items() if k in TimelineAudioClip.__dataclass_fields__})
            for clip in raw.get("audio_clips", [])
        ]
        for clip in audio_clips:
            clip.path = resolve_media(clip.path)
        chapters: list[Chapter] = []
        for ch_raw in raw.get("chapters", []):
            scene_fields = SceneBlock.__dataclass_fields__
            scenes = []
            for scene_raw in ch_raw.get("scenes", []):
                scene_data = {k: v for k, v in scene_raw.items() if k in scene_fields}
                for key in ("media_path", "bg_audio_path", "tts_audio_path"):
                    scene_data[key] = resolve_media(scene_data.get(key, ""))
                scenes.append(SceneBlock(**scene_data))
            ch_data = {k: v for k, v in ch_raw.items() if k != "scenes"}
            for key in ("default_media_path", "bg_audio_path"):
                ch_data[key] = resolve_media(ch_data.get(key, ""))
            chapters.append(Chapter(**ch_data, scenes=scenes))
        return cls(
            title=raw.get("title", "VideoLibro"),
            author=raw.get("author", "Autore"),
            source_file=raw.get("source_file", ""),
            settings=settings,
            chapters=chapters,
            audio_clips=audio_clips,
        )

    def migrate_legacy_audio_to_timeline(self) -> int:
        """Move legacy chapter/scene music settings into sequential timeline clips."""
        occupied = list(self.audio_clips)
        added = 0
        cursor = 0.0
        for chapter in self.chapters:
            chapter_start = cursor
            chapter_duration = (chapter.title_card_duration if chapter.show_title_card else 0.0)
            chapter_duration += sum(
                max(2.0, scene.tts_duration_sec if scene.tts_duration_sec > 0 else scene.duration_sec)
                + (scene.pause_after_sec if scene.pause_override else self.settings.global_pause_sec)
                for scene in chapter.scenes
            )
            chapter_end = chapter_start + chapter_duration
            chapter_path = chapter.bg_audio_path or (
                self.settings.global_bg_audio_path if chapter.bg_audio_enabled else ""
            )
            chapter_volume = (
                chapter.bg_audio_volume if chapter.bg_audio_path
                else self.settings.global_bg_audio_volume
            )
            chapter_migrated = False
            if chapter_path and Path(chapter_path).is_file() and chapter_end > chapter_start:
                try:
                    from .tts_engine import get_audio_duration

                    source_duration = get_audio_duration(chapter_path)
                    if source_duration > 0 and not any(
                        clip.start_sec < chapter_end and clip.end_sec > chapter_start
                        for clip in occupied
                    ):
                        clip = TimelineAudioClip(
                            chapter_path, chapter_start, chapter_duration,
                            source_duration, volume=chapter_volume, loop=True,
                        )
                        self.audio_clips.append(clip)
                        occupied.append(clip)
                        added += 1
                        chapter_migrated = True
                except Exception:
                    pass

            for scene_index, scene in enumerate(chapter.scenes):
                scene_start = chapter_start + (chapter.title_card_duration if chapter.show_title_card else 0.0)
                scene_start += sum(
                    max(2.0, prior.tts_duration_sec if prior.tts_duration_sec > 0 else prior.duration_sec)
                    + (prior.pause_after_sec if prior.pause_override else self.settings.global_pause_sec)
                    for prior in chapter.scenes[:scene_index]
                )
                scene_duration = max(2.0, scene.tts_duration_sec if scene.tts_duration_sec > 0 else scene.duration_sec)
                scene_duration += scene.pause_after_sec if scene.pause_override else self.settings.global_pause_sec
                scene_path = scene.bg_audio_path
                if scene_path and Path(scene_path).is_file() and not any(
                        not chapter_migrated
                        and clip.start_sec < scene_start + scene_duration and clip.end_sec > scene_start
                    for clip in occupied
                ):
                    try:
                        from .tts_engine import get_audio_duration

                        source_duration = get_audio_duration(scene_path)
                        if source_duration > 0:
                            clip = TimelineAudioClip(
                                scene_path, scene_start, scene_duration, source_duration,
                                volume=scene.bg_audio_volume if scene.bg_audio_volume is not None else chapter_volume,
                                loop=True,
                            )
                            self.audio_clips.append(clip)
                            occupied.append(clip)
                            added += 1
                    except Exception:
                        pass
            chapter.bg_audio_path = ""
            chapter.bg_audio_enabled = False
            for scene in chapter.scenes:
                scene.bg_audio_path = ""
                scene.bg_audio_enabled = False
                scene.bg_audio_volume = None
            cursor = chapter_end
        self.settings.global_bg_audio_path = ""
        return added
