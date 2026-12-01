import json
from pathlib import Path

import pytest

from PySide6.QtWidgets import QMessageBox

from videolibro.models import Chapter, SceneBlock, TimelineAudioClip, VideoBookProject
from videolibro.renderer import _append_timeline_audio_inputs, _zoompan_filter
from videolibro.ui.main_window import MainWindow


def test_timeline_audio_is_trimmed_and_delayed_to_segment_position(tmp_path) -> None:
    audio_path = tmp_path / "music.mp3"
    audio_path.write_bytes(b"audio")
    clip = TimelineAudioClip(
        path=str(audio_path),
        start_sec=7.0,
        duration_sec=3.0,
        source_duration_sec=12.0,
        source_start_sec=2.0,
        volume=0.4,
    )
    args: list[str] = []
    filters: list[str] = []

    next_input, labels = _append_timeline_audio_inputs(
        [clip], 5.0, 4.0, args, filters, 2, "music_"
    )

    assert next_input == 3
    assert labels == ["[music_0]"]
    assert args == ["-ss", "2.000", "-t", "2.000", "-i", str(audio_path)]
    assert filters == [
        "[2:a]atrim=duration=2.000,volume=0.400,adelay=2000|2000,"
        "apad=whole_dur=4.000,atrim=duration=4.000,music_0_source]"
    ]


def test_timeline_audio_outside_segment_adds_no_input(tmp_path) -> None:
    audio_path = tmp_path / "music.mp3"
    audio_path.write_bytes(b"audio")
    clip = TimelineAudioClip(str(audio_path), 10.0, 2.0, 12.0)
    args: list[str] = []
    filters: list[str] = []

    next_input, labels = _append_timeline_audio_inputs(
        [clip], 0.0, 5.0, args, filters, 2, "music_"
    )

    assert next_input == 2
    assert labels == []
    assert args == []
    assert filters == []


def test_missing_timeline_audio_source_is_reported() -> None:
    clip = TimelineAudioClip("missing.mp3", 0.0, 3.0, 3.0)

    with pytest.raises(FileNotFoundError, match="Timeline audio file not found"):
        _append_timeline_audio_inputs([clip], 0.0, 2.0, [], [], 2, "music_")


def test_looping_timeline_audio_seeks_within_source_duration(tmp_path) -> None:
    audio_path = tmp_path / "music.mp3"
    audio_path.write_bytes(b"audio")
    clip = TimelineAudioClip(
        str(audio_path),
        start_sec=0.0,
        duration_sec=10.0,
        source_duration_sec=3.0,
        source_start_sec=2.0,
        loop=True,
    )
    args: list[str] = []
    filters: list[str] = []

    _, labels = _append_timeline_audio_inputs(
        [clip], 2.5, 1.0, args, filters, 2, "music_"
    )

    assert labels == ["[music_0]"]
    assert args == [
        "-stream_loop", "-1", "-ss", "1.500", "-t", "1.000", "-i", str(audio_path)
    ]


def test_audio_clip_split_preserves_source_offset_and_volume() -> None:
    clip = TimelineAudioClip(
        path="music.mp3",
        start_sec=5.0,
        duration_sec=8.0,
        source_duration_sec=20.0,
        source_start_sec=3.0,
        volume=0.55,
    )

    right_clip = clip.split_at(9.0)

    assert right_clip is not None
    assert clip.duration_sec == 4.0
    assert right_clip.start_sec == 9.0
    assert right_clip.duration_sec == 4.0
    assert right_clip.source_start_sec == 7.0
    assert right_clip.volume == clip.volume
    assert right_clip.loop is clip.loop
    assert clip.split_at(5.1) is None


def test_project_round_trips_timeline_audio_clip(tmp_path) -> None:
    audio_path = tmp_path / "music.wav"
    audio_path.write_bytes(b"audio")
    project = VideoBookProject(
        audio_clips=[
            TimelineAudioClip(
                path=str(audio_path),
                start_sec=4.5,
                duration_sec=7.0,
                source_duration_sec=15.0,
                source_start_sec=2.0,
                volume=0.6,
            )
        ]
    )
    project_path = tmp_path / "book.vlibro"

    project.save(project_path)
    loaded = VideoBookProject.load(project_path)
    raw = json.loads(project_path.read_text(encoding="utf-8"))

    assert raw["audio_clips"][0]["start_sec"] == 4.5
    assert loaded.audio_clips[0].duration_sec == 7.0
    assert loaded.audio_clips[0].source_start_sec == 2.0
    assert loaded.audio_clips[0].volume == 0.6
    assert (tmp_path / "book_media" / "music.wav").is_file()
    assert raw["audio_clips"][0]["path"] == "book_media/music.wav"
    assert Path(loaded.audio_clips[0].path) == tmp_path / "book_media" / "music.wav"


def test_project_round_trips_scene_motion_and_transition_settings(tmp_path) -> None:
    project = VideoBookProject(
        chapters=[
            Chapter(
                scenes=[
                    SceneBlock(ken_burns="drift", transition="fade_black", transition_duration_sec=1.2)
                ]
            )
        ]
    )
    project_path = tmp_path / "visuals.vlibro"

    project.save(project_path)
    loaded = VideoBookProject.load(project_path)

    scene = loaded.chapters[0].scenes[0]
    assert scene.ken_burns == "drift"
    assert scene.transition == "fade_black"
    assert scene.transition_duration_sec == 1.2


def test_zoompan_filter_supports_smooth_diagonal_drift() -> None:
    filter_text = _zoompan_filter("drift", 1920, 1080, 30, 180)

    assert "zoompan=" in filter_text
    assert "cos(PI*on/(179))" in filter_text
    assert "y='ih/2" in filter_text


def test_timeline_audio_duck_filter_uses_clip_volume_and_narration_window(tmp_path) -> None:
    from videolibro.renderer import _append_timeline_audio_inputs

    audio_path = tmp_path / "music.wav"
    audio_path.write_bytes(b"audio")
    clip = TimelineAudioClip(str(audio_path), 0.0, 10.0, 10.0, volume=0.4)
    args: list[str] = []
    filters: list[str] = []

    _, labels = _append_timeline_audio_inputs(
        [clip], 0.0, 8.0, args, filters, 1, "music_",
        duck_speech_duration=6.0, ducking_factor=0.25,
    )

    assert labels == ["[music_0_duck]"]
    assert "volume=0.400" in filters[0]
    assert "0.4000" in filters[1]
    assert "0.1000" in filters[2]


def test_timeline_audio_duck_filter_waits_for_clip_start(tmp_path) -> None:
    audio_path = tmp_path / "late.wav"
    audio_path.write_bytes(b"audio")
    clip = TimelineAudioClip(str(audio_path), 3.0, 4.0, 4.0, volume=0.5)
    args: list[str] = []
    filters: list[str] = []

    _, labels = _append_timeline_audio_inputs(
        [clip], 0.0, 8.0, args, filters, 1, "music_",
        duck_speech_duration=5.0, ducking_factor=0.2,
    )

    assert labels == ["[music_0_duck]"]
    assert "if(lt(t,3.000),0.5000" in filters[2]
    assert "if(lt(t,5.000)" in filters[2]


def test_overlapping_timeline_music_clips_are_mixed_as_separate_inputs(tmp_path) -> None:
    first_path = tmp_path / "first.wav"
    second_path = tmp_path / "second.wav"
    first_path.write_bytes(b"first")
    second_path.write_bytes(b"second")
    clips = [
        TimelineAudioClip(str(first_path), 1.0, 4.0, 4.0, volume=0.25),
        TimelineAudioClip(str(second_path), 3.0, 4.0, 4.0, volume=0.6),
    ]
    args: list[str] = []
    filters: list[str] = []

    next_input, labels = _append_timeline_audio_inputs(clips, 0.0, 8.0, args, filters, 1, "music_")

    assert next_input == 3
    assert labels == ["[music_0]", "[music_1]"]
    assert "volume=0.250" in filters[0]
    assert "adelay=1000|1000" in filters[0]
    assert "volume=0.600" in filters[1]
    assert "adelay=3000|3000" in filters[1]


def test_legacy_project_without_timeline_audio_loads(tmp_path) -> None:
    project_path = tmp_path / "legacy.vlibro"
    project_path.write_text('{"title": "Legacy", "chapters": []}', encoding="utf-8")

    loaded = VideoBookProject.load(project_path)

    assert loaded.title == "Legacy"
    assert loaded.audio_clips == []


def test_legacy_chapter_and_scene_music_migrate_to_sequential_timeline_clips(tmp_path, monkeypatch) -> None:
    chapter_music = tmp_path / "chapter.mp3"
    scene_music = tmp_path / "scene.mp3"
    chapter_music.write_bytes(b"chapter")
    scene_music.write_bytes(b"scene")
    chapter = Chapter(
        title_card_duration=2.0,
        bg_audio_path=str(chapter_music),
        bg_audio_volume=0.3,
        scenes=[
            SceneBlock(duration_sec=3.0, bg_audio_path=str(scene_music), bg_audio_volume=0.6),
            SceneBlock(duration_sec=4.0),
        ],
    )
    project = VideoBookProject(chapters=[chapter])
    monkeypatch.setattr("videolibro.tts_engine.get_audio_duration", lambda _path: 10.0)

    migrated = project.migrate_legacy_audio_to_timeline()

    assert migrated == 1
    assert len(project.audio_clips) == 1
    assert project.audio_clips[0].start_sec == 0.0
    assert project.audio_clips[0].duration_sec == 2.0 + 3.8 + 4.8
    assert project.audio_clips[0].volume == 0.3
    assert project.audio_clips[0].loop
    assert project.audio_clips[0].path == str(chapter_music)
    assert chapter.bg_audio_path == ""
    assert chapter.scenes[0].bg_audio_path == ""
    assert project.compute_timeline()[0].bg_audio_path == ""


def test_chapter_audio_can_be_applied_to_the_whole_chapter(tmp_path, monkeypatch) -> None:
    audio_path = tmp_path / "chapter.wav"
    audio_path.write_bytes(b"audio")
    scene = SceneBlock(bg_audio_path="scene.wav", bg_audio_enabled=True)
    chapter = Chapter(bg_audio_path=str(audio_path), scenes=[scene])
    project = VideoBookProject(chapters=[chapter])
    window = MainWindow.__new__(MainWindow)
    window._sel_chapter = 0
    window.project = project
    window._refresh_timeline_and_preview = lambda: None
    window._populate_inspector = lambda: None
    window._refresh_active_test_audio = lambda: None

    class StatusLabel:
        text = ""

        def setText(self, text: str) -> None:
            self.text = text

    window.lbl_status = StatusLabel()
    monkeypatch.setattr("videolibro.ui.main_window.get_audio_duration", lambda _: 3.0)
    monkeypatch.setattr(
        QMessageBox,
        "question",
        lambda *args, **kwargs: QMessageBox.StandardButton.Yes,
    )

    MainWindow.apply_chapter_audio_to_timeline(window)

    clip = project.audio_clips[0]
    assert clip.start_sec == 0.0
    assert clip.duration_sec == project.total_duration()
    assert clip.loop
    assert chapter.bg_audio_path == ""
    assert not chapter.bg_audio_enabled
    assert scene.bg_audio_path == ""
    assert scene.bg_audio_enabled is False


def test_audio_clips_can_be_added_sequentially_at_timeline_position(tmp_path, monkeypatch) -> None:
    project = VideoBookProject(
        chapters=[
            Chapter(
                show_title_card=False,
                scenes=[SceneBlock(duration_sec=30.0, pause_after_sec=0.0, pause_override=True)],
            )
        ]
    )
    window = MainWindow.__new__(MainWindow)
    window._sel_chapter = 0
    window._sel_scene = None
    window._selected_audio_clip = None
    window._timeline_audio_insert_position = 0.0
    window.workspace_dir = tmp_path
    window.project = project
    window._refresh_timeline_and_preview = lambda: None

    class StatusLabel:
        def setText(self, text: str) -> None:
            pass

    window.lbl_status = StatusLabel()
    paths = [tmp_path / "song1.mp3", tmp_path / "song2.mp3", tmp_path / "song3.mp3"]
    durations = {str(paths[0]): 5.0, str(paths[1]): 6.0, str(paths[2]): 4.0}
    monkeypatch.setattr(
        "videolibro.ui.main_window.QFileDialog.getOpenFileName",
        lambda *args, **kwargs: (str(paths.pop(0)), ""),
    )
    monkeypatch.setattr(
        "videolibro.ui.main_window.get_audio_duration",
        lambda path: durations[path],
    )

    MainWindow.add_timeline_audio_clip(window)
    MainWindow.add_timeline_audio_clip(window)
    window._timeline_audio_insert_position = 12.0
    MainWindow.add_timeline_audio_clip(window)

    assert [(clip.start_sec, clip.duration_sec) for clip in project.audio_clips] == [
        (0.0, 5.0),
        (5.0, 6.0),
        (12.0, 4.0),
    ]
    assert window._timeline_audio_insert_position == 16.0


def test_new_timeline_song_defaults_to_after_last_existing_clip(tmp_path, monkeypatch) -> None:
    audio_path = tmp_path / "new.mp3"
    audio_path.write_bytes(b"audio")
    project = VideoBookProject(chapters=[Chapter(scenes=[SceneBlock(duration_sec=20.0)])])
    project.audio_clips = [TimelineAudioClip(str(audio_path), 0.0, 8.0, 8.0)]
    window = MainWindow.__new__(MainWindow)
    window.workspace_dir = tmp_path
    window.project = project
    window._sel_chapter = 0
    window._sel_scene = 0
    window._timeline_audio_insert_position = None
    window._selected_audio_clip = None
    window._refresh_timeline_and_preview = lambda: None
    window.lbl_status = type("Status", (), {"setText": lambda self, _text: None})()

    class Dialog:
        @staticmethod
        def getOpenFileName(*_args, **_kwargs):
            return str(audio_path), "Audio"

    monkeypatch.setattr("videolibro.ui.main_window.QFileDialog", Dialog)
    monkeypatch.setattr("videolibro.ui.main_window.get_audio_duration", lambda _path: 5.0)
    MainWindow.add_timeline_audio_clip(window)

    assert project.audio_clips[-1].start_sec == 8.0
    assert project.audio_clips[-1].duration_sec == 5.0


def test_timeline_can_insert_a_song_at_explicit_position(tmp_path, monkeypatch) -> None:
    audio_path = tmp_path / "new.mp3"
    audio_path.write_bytes(b"audio")
    project = VideoBookProject(chapters=[Chapter(scenes=[SceneBlock(duration_sec=20.0)])])
    project.audio_clips = [TimelineAudioClip(str(audio_path), 0.0, 8.0, 8.0)]
    window = MainWindow.__new__(MainWindow)
    window.workspace_dir = tmp_path
    window.project = project
    window._sel_chapter = 0
    window._sel_scene = 0
    window._timeline_audio_insert_position = 3.0
    window._selected_audio_clip = None
    window._refresh_timeline_and_preview = lambda: None
    window.lbl_status = type("Status", (), {"setText": lambda self, _text: None})()

    class Dialog:
        @staticmethod
        def getOpenFileName(*_args, **_kwargs):
            return str(audio_path), "Audio"

    monkeypatch.setattr("videolibro.ui.main_window.QFileDialog", Dialog)
    monkeypatch.setattr("videolibro.ui.main_window.get_audio_duration", lambda _path: 5.0)
    MainWindow.add_timeline_audio_clip(window)

    assert project.audio_clips[-1].start_sec == 3.0
    assert project.audio_clips[-1].duration_sec == 5.0
