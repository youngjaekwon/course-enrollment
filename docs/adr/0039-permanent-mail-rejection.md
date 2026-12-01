# 0039. 메일 서버 오류: 받는 주소 거절은 다시 보내지 않고, 예외에는 종류와 응답 코드만 남김

- 상태: 승인, 거절된 메일의 선점은 대체됨 ([0046](0046-mail-rejection-record.md))
- 날짜: 2026-12-01

## 맥락

- 메일 작업은 `OSError`를 일시 오류로 보고 최대 10번 재시도합니다. 실패하면 선점을 풀고, 재발송 스캔이 1일 동안 다시 큐에 넣습니다([ADR 0021](0021-confirmation-mail-recovery.md)). `smtplib.SMTPException`은 `OSError`의 하위 클래스라서, 메일 서버가 받는 주소를 거절해도 같은 흐름을 탑니다(#89).
- `SMTPRecipientsRefused`와 응답 코드가 있는 SMTP 예외의 메시지에는 받는 주소가 들어갈 수 있습니다. 이 예외가 작업 밖으로 나가면 `mail_send_failed`의 traceback뿐 아니라 Celery의 재시도·실패 로그, django-structlog의 `task_retrying`·`task_failed`, OpenTelemetry span의 예외 이벤트와 `celery.retry.reason`에도 메시지가 그대로 남습니다.
- [ADR 0025](0025-observability-pipeline.md)는 이메일 같은 개인정보를 로그에 넣지 않기로 했습니다.

## 결정

**예외 바꾸기**

- 메일을 보내다 난 `OSError`는 그 자리에서 주소가 없는 예외로 바꿔 다시 던집니다. 메시지에는 원래 예외 종류와 SMTP 응답 코드만 넣고, 원래 예외는 traceback에 이어 붙이지 않습니다(`from None`).
- 바꾼 예외는 `send_mail` span 안에서 던지므로, span의 예외 이벤트에도 바꾼 예외만 남습니다.

**영구 오류와 일시 오류**

- 받는 주소를 5xx로 거절한 경우(`SMTPRecipientsRefused`)만 영구 오류(`MailRejectedError`)로 봅니다. 작업을 재시도하지 않고, 선점(`confirmation_sent_at`, `reminder_sent_at`)을 풀지 않습니다. 재발송 스캔과 안내 메일 스캔도 그 신청을 다시 넣지 않습니다. 작업은 실패로 끝납니다.
- 그 밖의 메일 서버 오류(연결 실패, 4xx 응답, 인증 실패 같은 다른 5xx 응답)는 지금처럼 일시 오류(`MailServerError`)로 보고, 선점을 푼 뒤 재시도합니다.
- `mail_send_failed`는 두 경우 모두 남깁니다. ADR 0025의 "`mail_send_failed`는 선점을 푼 뒤에 남긴다"는 일시 오류에만 해당합니다. 선점 뒤에 `mail_sent`도 `mail_send_failed`도 없으면 ADR 0021의 3번이라는 판단은 그대로입니다.

## 검토한 대안

- **모든 5xx를 영구 오류로 보기**: 인증 실패(535)나 보내는 주소 거절처럼 설정이 틀려 모든 메일이 거절될 때도 선점이 남습니다. 설정을 고친 뒤에도 그동안 실패한 메일을 다시 보내지 않습니다.
- **영구 오류에서도 선점을 풀기**: 작업 재시도는 멈추지만, 재발송 스캔이 1일 동안 10분마다 다시 넣습니다.
- **발송 실패를 기록하는 필드 추가(`confirmation_failed_at` 등)**: 관리자가 거절된 신청을 따로 볼 수 있지만, 모델 필드와 스캔 조건이 늘어납니다.
- **로그 processor에서 주소 지우기, 또는 `mail_send_failed`만 필드로 남기기**: 우리 로그는 막지만, Celery와 django-structlog의 작업 로그와 span에 남는 메시지는 각각 따로 막아야 합니다.

## 결과

- 받는 주소가 거절된 신청은 `confirmation_sent_at`이 채워져 있어 보낸 것처럼 보입니다. 로그의 `mail_send_failed`와 `MailRejectedError`로 찾습니다. ADR 0021의 3번과 같은 한계입니다. 거절된 시각을 따로 기록하는 일은 #102에서 합니다.
- 메일 서버 오류의 원래 traceback(smtplib 안쪽 위치)은 남지 않습니다. 원인은 예외 종류와 응답 코드로 봅니다.
- 받는 주소를 DATA 단계에서 거절하는 메일 서버는 `SMTPDataError`를 돌려주므로, 일시 오류로 보고 재시도합니다.
- ADR 0021의 "메일 서버 오류는 최대 10번 재시도"와 ADR 0025의 `mail_send_failed` 설명 중 영구 오류에 해당하는 부분을 대체합니다.
