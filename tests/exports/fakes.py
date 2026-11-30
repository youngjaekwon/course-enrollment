SPREADSHEET_ID = "spreadsheet-id"


def raise_next(errors: list[Exception]) -> None:
    if errors:
        raise errors.pop(0)


class FakeWorksheet:
    def __init__(self, title: str, rows: int, cols: int, write_errors: list[Exception]) -> None:
        self.title = title
        self.size = (rows, cols)
        self.url = f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/edit#gid=1"
        self.rows: list[list[str]] = []
        self.value_input_option: str | None = None
        self.write_errors = write_errors

    def update(self, values: list[list[str]], *, value_input_option: str | None = None) -> None:
        raise_next(self.write_errors)
        self.rows = values
        self.value_input_option = value_input_option


class FakeSpreadsheet:
    def __init__(self, service_account_email: str) -> None:
        self.service_account_email = service_account_email
        self.worksheets: list[FakeWorksheet] = []
        self.connected_as: str | None = None
        self.scopes: list[str] = []
        self.timeout: float | None = None
        self.open_errors: list[Exception] = []
        self.add_errors: list[Exception] = []
        self.write_errors: list[Exception] = []

    def add_worksheet(self, title: str, rows: int, cols: int) -> FakeWorksheet:
        raise_next(self.add_errors)
        worksheet = FakeWorksheet(title, rows, cols, self.write_errors)
        self.worksheets.append(worksheet)
        return worksheet

    def del_worksheet(self, worksheet: FakeWorksheet) -> None:
        self.worksheets.remove(worksheet)


class FakeClient:
    def __init__(self, spreadsheet: FakeSpreadsheet) -> None:
        self.spreadsheet = spreadsheet

    def set_timeout(self, timeout: float) -> None:
        self.spreadsheet.timeout = timeout

    def open_by_key(self, key: str) -> FakeSpreadsheet:
        raise_next(self.spreadsheet.open_errors)
        assert key == SPREADSHEET_ID
        return self.spreadsheet
