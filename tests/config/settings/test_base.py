from django.views.debug import SafeExceptionReporterFilter


def test_service_account_settings_are_hidden_on_debug_error_page() -> None:
    shown = {
        name: value
        for name, value in SafeExceptionReporterFilter().get_safe_settings().items()
        if name.startswith("GOOGLE_SERVICE_ACCOUNT")
    }

    assert shown
    assert set(shown.values()) == {SafeExceptionReporterFilter.cleansed_substitute}
