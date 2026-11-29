from videolibro.models import Chapter, ProjectSettings, SceneBlock, VideoBookProject
from videolibro.ui.main_window import MainWindow


def _preview_state(project: VideoBookProject, test_index: int = 0) -> tuple[MainWindow, list[int]]:
    replayed: list[int] = []

    def record_replay(idx: int) -> None:
        replayed.append(idx)

    window = MainWindow.__new__(MainWindow)
    window._is_testing = True
    window._test_index = test_index
    window._test_entries = project.compute_timeline()
    window.project = project
    window._play_test_entry = record_replay
    window.stop_full_preview = lambda: None
    return window, replayed


def test_audio_change_restarts_current_preview_entry() -> None:
    scene = SceneBlock(bg_audio_path="previous.mp3")
    project = VideoBookProject(chapters=[Chapter(show_title_card=False, scenes=[scene])])
    window, replayed = _preview_state(project)

    scene.bg_audio_path = "updated.mp3"
    MainWindow._refresh_active_test_audio(window)

    assert replayed == [0]
    assert window._test_entries[0].bg_audio_path == "updated.mp3"


def test_audio_change_on_later_scene_refreshes_queue_without_restart() -> None:
    scenes = [SceneBlock(bg_audio_path="current.mp3"), SceneBlock(bg_audio_path="previous.mp3")]
    project = VideoBookProject(chapters=[Chapter(show_title_card=False, scenes=scenes)])
    window, replayed = _preview_state(project)

    scenes[1].bg_audio_path = "updated.mp3"
    MainWindow._refresh_active_test_audio(window)

    assert replayed == []
    assert window._test_entries[1].bg_audio_path == "updated.mp3"


def test_combined_global_and_scene_music_are_split_for_preview() -> None:
    scene = SceneBlock(bg_audio_path="scene.mp3", bg_audio_volume=0.45)
    project = VideoBookProject(
        settings=ProjectSettings(global_bg_audio_path="global.mp3", global_bg_audio_volume=0.2),
        chapters=[Chapter(show_title_card=False, scenes=[scene])],
    )
    window = MainWindow.__new__(MainWindow)
    window.project = project
    entry = project.compute_timeline()[0]

    assert MainWindow._background_audio_tracks(window, entry) == [
        ("global.mp3", 0.2),
        ("scene.mp3", 0.45),
    ]


def test_clicking_timeline_scene_seeks_full_preview() -> None:
    project = VideoBookProject(
        chapters=[
            Chapter(
                show_title_card=False,
                scenes=[SceneBlock(text="First"), SceneBlock(text="Second")],
            )
        ]
    )
    entries = project.compute_timeline()
    replayed: list[int] = []

    def record_replay(idx: int) -> None:
        replayed.append(idx)

    window = MainWindow.__new__(MainWindow)
    window._is_testing = True
    window._test_entries = entries
    window._play_test_entry = record_replay

    MainWindow._on_timeline_selected(window, 0, 1)

    assert replayed == [1]
