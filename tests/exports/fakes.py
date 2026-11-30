SPREADSHEET_ID = "spreadsheet-id"


class FakeWorksheet:
    def __init__(self, title: str, rows: int, cols: int) -> None:
        self.title = title
        self.size = (rows, cols)
        self.url = f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/edit#gid=1"
        self.rows: list[list[str]] = []
        self.value_input_option: str | None = None
        self.write_error: Exception | None = None

    def update(self, values: list[list[str]], *, value_input_option: str | None = None) -> None:
        if self.write_error:
            raise self.write_error
        self.rows = values
        self.value_input_option = value_input_option


class FakeSpreadsheet:
    def __init__(self, service_account_email: str) -> None:
        self.service_account_email = service_account_email
        self.worksheets: list[FakeWorksheet] = []
        self.connected_as: str | None = None
        self.scopes: list[str] = []
        self.timeout: float | None = None
        self.open_error: Exception | None = None
        self.add_error: Exception | None = None
        self.write_error: Exception | None = None

    def add_worksheet(self, title: str, rows: int, cols: int) -> FakeWorksheet:
        if self.add_error:
            raise self.add_error
        worksheet = FakeWorksheet(title, rows, cols)
        worksheet.write_error = self.write_error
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
        if self.spreadsheet.open_error:
            raise self.spreadsheet.open_error
        assert key == SPREADSHEET_ID
        return self.spreadsheet
