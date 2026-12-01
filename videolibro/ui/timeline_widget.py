"""Interactive multi-track visual timeline widget for VideoLibro Studio."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QPoint, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QMouseEvent, QPainter, QPen
from PySide6.QtWidgets import QAbstractScrollArea, QWidget

from ..i18n import tr
from ..models import TimelineAudioClip, TimelineEntry


class TimelineWidget(QWidget):
    """Custom-painted multi-track timeline (Chapters, Scenes/Text, Media, Audio)."""

    entrySelected = Signal(int, object)  # (chapter_index, scene_index_or_None)
    audioClipSelected = Signal(int, float)
    audioClipEdited = Signal(int)
    audioPositionSelected = Signal(float)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._entries: list[TimelineEntry] = []
        self._audio_clips: list[TimelineAudioClip] = []
        self._total_duration: float = 0.0
        self._px_per_sec: float = 28.0
        self._selected_key: tuple[int, int | None] | None = None
        self._playhead_sec: float | None = None
        self._hit_boxes: list[tuple[QRectF, TimelineEntry]] = []
        self._audio_hit_boxes: list[tuple[QRectF, int]] = []
        self._selected_audio_clip: int | None = None
        self._audio_insert_position: float | None = None
        self._audio_drag_index: int | None = None
        self._audio_drag_mode = ""
        self._audio_drag_x = 0.0
        self._audio_drag_values: tuple[float, float, float] | None = None
        self._audio_drag_changed = False
        self._lang: str = "it"
        self.setMinimumHeight(230)
        self.setMouseTracking(True)

    def set_language(self, lang: str) -> None:
        self._lang = lang
        self.update()

    def set_timeline(
        self,
        entries: list[TimelineEntry],
        total_duration: float,
        audio_clips: list[TimelineAudioClip] | None = None,
    ) -> None:
        self._entries = entries
        self._audio_clips = audio_clips or []
        self._total_duration = max(10.0, total_duration)
        needed_w = max(860, int(self._total_duration * self._px_per_sec) + 180)
        self.setMinimumWidth(needed_w)
        self.update()

    def set_selected_audio_clip(self, clip_index: int | None) -> None:
        self._selected_audio_clip = clip_index
        self.update()

    def set_audio_insert_position(self, time_sec: float | None) -> None:
        self._audio_insert_position = (
            max(0.0, min(self._total_duration, time_sec)) if time_sec is not None else None
        )
        self.update()

    def set_selected(self, chapter_idx: int, scene_idx: int | None) -> None:
        self._selected_key = (chapter_idx, scene_idx)
        self.update()

    def set_playhead(self, time_sec: float | None) -> None:
        self._playhead_sec = max(0.0, time_sec) if time_sec is not None else None
        if self._playhead_sec is not None:
            parent = self.parentWidget()
            while parent is not None and not isinstance(parent, QAbstractScrollArea):
                parent = parent.parentWidget()
            if isinstance(parent, QAbstractScrollArea):
                target = max(0, int(128 + self._playhead_sec * self._px_per_sec - parent.viewport().width() * 0.65))
                parent.horizontalScrollBar().setValue(target)
        self.update()

    def zoom_in(self) -> None:
        self._px_per_sec = min(90.0, self._px_per_sec * 1.25)
        self.set_timeline(self._entries, self._total_duration, self._audio_clips)

    def zoom_out(self) -> None:
        self._px_per_sec = max(8.0, self._px_per_sec / 1.25)
        self.set_timeline(self._entries, self._total_duration, self._audio_clips)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        label_w = 128

        # Background
        painter.fillRect(0, 0, w, h, QColor("#11141C"))

        # Track definitions
        tracks = [
            (tr(self._lang, "tl_track_chapters"), 28, 34, QColor("#171B26")),
            (tr(self._lang, "tl_track_scenes"), 66, 42, QColor("#141822")),
            (tr(self._lang, "tl_track_media"), 112, 34, QColor("#171B26")),
            (tr(self._lang, "tl_track_audio"), 150, 34, QColor("#141822")),
            ("MUSICA TIMELINE" if self._lang == "it" else "TIMELINE MUSIC", 188, 30, QColor("#171B26")),
        ]

        # Draw track lanes & headers
        header_font = QFont("Segoe UI", 8, QFont.Weight.Bold)
        painter.setFont(header_font)
        for name, y, th, bg in tracks:
            painter.fillRect(label_w, y, w - label_w, th, bg)
            painter.fillRect(0, y, label_w - 2, th, QColor("#1B202D"))
            painter.setPen(QColor("#9AA4B8"))
            painter.drawText(10, y, label_w - 16, th, Qt.AlignmentFlag.AlignVCenter, name)

        # Time ruler
        painter.fillRect(label_w, 0, w - label_w, 24, QColor("#1A1F2B"))
        painter.setPen(QPen(QColor("#2C3447"), 1))
        painter.drawLine(label_w, 24, w, 24)

        step_sec = 5 if self._px_per_sec >= 20 else 10
        ruler_font = QFont("Segoe UI", 8)
        painter.setFont(ruler_font)
        t = 0
        while t <= self._total_duration + step_sec:
            x = label_w + t * self._px_per_sec
            painter.setPen(QPen(QColor("#3A445C"), 1))
            painter.drawLine(int(x), 14, int(x), 24)
            painter.setPen(QColor("#7F8BA3"))
            mins, secs = divmod(int(t), 60)
            painter.drawText(int(x) + 3, 2, 48, 16, Qt.AlignmentFlag.AlignLeft, f"{mins:02d}:{secs:02d}")
            t += step_sec

        # Draw timeline blocks
        self._hit_boxes.clear()
        self._audio_hit_boxes.clear()
        block_font = QFont("Segoe UI", 8)
        painter.setFont(block_font)

        for entry in self._entries:
            x = label_w + entry.start_sec * self._px_per_sec
            bw = max(6.0, entry.duration_sec * self._px_per_sec - 2.0)
            is_sel = self._selected_key == (entry.chapter_index, entry.scene_index)

            if entry.kind == "title_card":
                rect = QRectF(x, 31, bw, 28)
                fill = QColor("#D4A14E") if is_sel else QColor("#9C7434")
                border = QColor("#FFF3D1") if is_sel else QColor("#C69749")
                painter.setBrush(QBrush(fill))
                painter.setPen(QPen(border, 1.5 if is_sel else 1.0))
                painter.drawRoundedRect(rect, 4, 4)
                painter.setPen(QColor("#111318"))
                painter.drawText(rect.adjusted(6, 0, -4, 0), Qt.AlignmentFlag.AlignVCenter, entry.label)
                self._hit_boxes.append((rect, entry))
            else:
                # Scene / Text track
                rect = QRectF(x, 69, bw, 36)
                fill = QColor("#3B6EB8") if is_sel else QColor("#284B7E")
                border = QColor("#9CC2FF") if is_sel else QColor("#3B69AB")
                painter.setBrush(QBrush(fill))
                painter.setPen(QPen(border, 1.8 if is_sel else 1.0))
                painter.drawRoundedRect(rect, 4, 4)
                painter.setPen(QColor("#F0F4FA"))
                if bw > 24:
                    painter.drawText(rect.adjusted(6, 0, -4, 0), Qt.AlignmentFlag.AlignVCenter, entry.label)
                self._hit_boxes.append((rect, entry))

                # Media track
                m_rect = QRectF(x, 115, bw, 28)
                if entry.media_type == "video":
                    m_col = QColor("#7A459E")
                    m_lbl = "VIDEO"
                elif entry.media_type == "image":
                    m_col = QColor("#2E7D6B")
                    m_lbl = "IMG"
                else:
                    m_col = QColor("#252B3B")
                    m_lbl = "SFONDO"
                painter.setBrush(QBrush(m_col))
                painter.setPen(QPen(QColor("#3D465E"), 1))
                painter.drawRoundedRect(m_rect, 3, 3)
                if bw > 34:
                    painter.setPen(QColor("#E6ECF5"))
                    painter.drawText(m_rect.adjusted(5, 0, -3, 0), Qt.AlignmentFlag.AlignVCenter, m_lbl)
                self._hit_boxes.append((m_rect, entry))

                # Audio track (TTS + BGM volume indicator)
                a_rect = QRectF(x, 153, bw, 28)
                a_col = QColor("#2D6A4F") if entry.has_tts else QColor("#2D3548")
                painter.setBrush(QBrush(a_col))
                painter.setPen(QPen(QColor("#3D465E"), 1))
                painter.drawRoundedRect(a_rect, 3, 3)
                if entry.bg_audio_path and entry.bg_audio_volume > 0:
                    vol_h = max(3.0, 22.0 * min(1.0, entry.bg_audio_volume))
                    painter.fillRect(
                        QRectF(x + 2, 153 + 26 - vol_h, max(2.0, bw - 4), vol_h),
                        QColor(224, 180, 106, 95),
                    )
                if bw > 36:
                    painter.setPen(QColor("#DCE6F2"))
                    tts_txt = "TTS ✓" if entry.has_tts else "TTS auto"
                    painter.drawText(a_rect.adjusted(5, 0, -3, 0), Qt.AlignmentFlag.AlignVCenter, tts_txt)
                self._hit_boxes.append((a_rect, entry))

                # Red marker for the final pause, after the narrated portion.
                if entry.pause_sec > 0:
                    pause_x = label_w + (entry.end_sec - entry.pause_sec) * self._px_per_sec
                    painter.setPen(QPen(QColor("#FF4545"), 2.2))
                    painter.drawLine(int(pause_x), 67, int(pause_x), 182)
                    painter.setPen(QColor("#FF7777"))
                    painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
                    painter.drawText(int(pause_x) + 3, 65, f"⏸ {entry.pause_sec:.1f}s")

        for clip_index, clip in enumerate(self._audio_clips):
            x = label_w + clip.start_sec * self._px_per_sec
            width = max(6.0, clip.duration_sec * self._px_per_sec - 2.0)
            rect = QRectF(x, 189, width, 27)
            selected = clip_index == self._selected_audio_clip
            painter.setBrush(QColor("#B77A2E") if selected else QColor("#795020"))
            painter.setPen(QPen(QColor("#FFE0A6") if selected else QColor("#D09A4E"), 1.5 if selected else 1))
            painter.drawRoundedRect(rect, 3, 3)
            volume_height = max(2.0, 21.0 * min(1.0, max(0.0, clip.volume)))
            painter.fillRect(
                QRectF(x + 2, 214 - volume_height, max(2.0, width - 4), volume_height),
                QColor(255, 207, 129, 95),
            )
            if width > 42:
                painter.setPen(QColor("#FFF4DF"))
                clip_label = f"RIPETI: {Path(clip.path).name}" if clip.loop else Path(clip.path).name
                painter.drawText(
                    rect.adjusted(7, 0, -5, 0),
                    Qt.AlignmentFlag.AlignVCenter,
                    clip_label,
                )
            self._audio_hit_boxes.append((rect, clip_index))

        if self._audio_insert_position is not None:
            insert_x = label_w + self._audio_insert_position * self._px_per_sec
            painter.setPen(QPen(QColor("#F2D16B"), 1.5, Qt.PenStyle.DashLine))
            painter.drawLine(int(insert_x), 188, int(insert_x), 217)

        if self._playhead_sec is not None:
            play_x = label_w + self._playhead_sec * self._px_per_sec
            painter.setPen(QPen(QColor("#43E6A8"), 2.5))
            painter.drawLine(int(play_x), 24, int(play_x), 219)
            painter.setBrush(QColor("#43E6A8"))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawPolygon([QPoint(int(play_x)-5, 24), QPoint(int(play_x)+5, 24), QPoint(int(play_x), 31)])

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        pos = event.position()
        if event.button() == Qt.MouseButton.LeftButton:
            for rect, clip_index in self._audio_hit_boxes:
                if rect.contains(pos):
                    self._selected_audio_clip = clip_index
                    self._audio_drag_index = clip_index
                    self._audio_drag_x = pos.x()
                    self._audio_drag_values = (
                        self._audio_clips[clip_index].start_sec,
                        self._audio_clips[clip_index].source_start_sec,
                        self._audio_clips[clip_index].duration_sec,
                    )
                    edge_size = min(9.0, rect.width() / 3)
                    if pos.x() <= rect.left() + edge_size:
                        self._audio_drag_mode = "left"
                    elif pos.x() >= rect.right() - edge_size:
                        self._audio_drag_mode = "right"
                    else:
                        self._audio_drag_mode = "move"
                    self._audio_drag_changed = False
                    clip_position = max(0.0, (pos.x() - 128) / self._px_per_sec)
                    self.audioClipSelected.emit(clip_index, clip_position)
                    self.update()
                    return
            if 188 <= pos.y() <= 217:
                clip_position = max(0.0, min(self._total_duration, (pos.x() - 128) / self._px_per_sec))
                self._audio_insert_position = clip_position
                self._selected_audio_clip = None
                self.audioPositionSelected.emit(clip_position)
                self.update()
                return
        for rect, entry in self._hit_boxes:
            if rect.contains(pos):
                self._selected_key = (entry.chapter_index, entry.scene_index)
                self.update()
                self.entrySelected.emit(entry.chapter_index, entry.scene_index)
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if (
            self._audio_drag_index is None
            or self._audio_drag_values is None
            or not event.buttons() & Qt.MouseButton.LeftButton
        ):
            super().mouseMoveEvent(event)
            return
        index = self._audio_drag_index
        clip = self._audio_clips[index]
        original_start, original_source_start, original_duration = self._audio_drag_values
        delta = (event.position().x() - self._audio_drag_x) / self._px_per_sec
        minimum_duration = 0.25
        ordered = sorted(
            (i, other) for i, other in enumerate(self._audio_clips) if i != index
        )
        previous_end = max(
            (other.end_sec for _, other in ordered if other.end_sec <= original_start),
            default=0.0,
        )
        next_start = min(
            (other.start_sec for _, other in ordered if other.start_sec >= original_start + original_duration),
            default=self._total_duration,
        )
        original_end = original_start + original_duration

        if self._audio_drag_mode == "move":
            new_start = max(previous_end, min(next_start - original_duration, original_start + delta))
            clip.start_sec = new_start
        elif self._audio_drag_mode == "left":
            lower = (
                previous_end
                if clip.loop
                else max(previous_end, original_start - original_source_start)
            )
            new_start = max(lower, min(original_end - minimum_duration, original_start + delta))
            clip.start_sec = new_start
            clip.source_start_sec = original_source_start + new_start - original_start
            if clip.loop and clip.source_duration_sec > 0:
                clip.source_start_sec %= clip.source_duration_sec
            clip.duration_sec = original_end - new_start
        elif self._audio_drag_mode == "right":
            source_limit = clip.source_duration_sec - original_source_start
            max_duration = next_start - original_start
            if not clip.loop:
                max_duration = min(max_duration, source_limit)
            new_duration = max(minimum_duration, min(max_duration, original_duration + delta))
            clip.duration_sec = new_duration

        self._audio_drag_changed = (
            clip.start_sec != original_start
            or clip.source_start_sec != original_source_start
            or clip.duration_sec != original_duration
        )
        self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self._audio_drag_index is not None:
            index = self._audio_drag_index
            if self._audio_drag_changed:
                self.audioClipEdited.emit(index)
            self._audio_drag_index = None
            self._audio_drag_values = None
            self._audio_drag_mode = ""
            self._audio_drag_changed = False
            self.update()
            return
        super().mouseReleaseEvent(event)
