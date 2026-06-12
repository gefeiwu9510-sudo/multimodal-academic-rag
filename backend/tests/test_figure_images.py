from app.services.ingestion.images import is_valid_image, prepare_figure_images


def test_is_valid_image_rejects_short_header():
    assert not is_valid_image(b"\x89PNG\r\n\x1a\n")


def test_prepare_figure_images_uses_placeholder_for_invalid():
    full, thumb = prepare_figure_images(b"\x89PNG\r\n\x1a\n")
    assert is_valid_image(full)
    assert is_valid_image(thumb)
