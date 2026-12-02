import { request } from "../js/api.js";
import { koreanDate, koreanDateTime, seoulToday } from "../js/date.js";
import { setFieldError, showFieldErrors } from "../js/form.js";
import { cloneTemplate } from "../js/template.js";
import { hideToast, showToast } from "../js/toast.js";

const APPLY_API = "/api/applications/";
const RETRY_TICK_MS = 1000;
const MISSING_MESSAGES = {
  name: "이름을 입력해 주세요.",
  phone: "전화번호를 입력해 주세요.",
  email: "이메일을 입력해 주세요.",
  postal_code: "우편번호 찾기로 주소를 선택해 주세요.",
  address: "주소를 입력해 주세요.",
  contact_date: "연락 가능 날짜를 선택해 주세요.",
  privacy_agreed: "개인정보 수집 및 이용에 동의해야 신청할 수 있습니다.",
};
const INVALID_EMAIL_MESSAGE = "이메일 형식이 올바르지 않습니다. name@example.com처럼 입력해 주세요.";
const PAST_DATE_MESSAGE = "지난 날짜는 선택할 수 없습니다.";
const FORM_HEADING = "신청서 작성";
const DONE_HEADING = "신청 완료";

const form = document.querySelector("[data-apply-form]");

function problemOf(control) {
  const missing = control.type === "checkbox" ? !control.checked : !control.value.trim();
  if (missing) {
    return MISSING_MESSAGES[control.name];
  }
  if (control.validity.typeMismatch) {
    return INVALID_EMAIL_MESSAGE;
  }
  if (control.validity.rangeUnderflow) {
    return PAST_DATE_MESSAGE;
  }
  if (control.validity.rangeOverflow) {
    return `교육 시작일인 ${koreanDate(control.max, { omitCurrentYear: true })}까지 선택할 수 있습니다.`;
  }
  return "";
}

function errorSummary(count) {
  return `입력 내용을 확인해 주세요. ${count}개 항목에 오류가 있습니다.`;
}

function setUpApplyForm() {
  const fieldset = form.querySelector("[data-apply-fieldset]");
  const submit = form.querySelector("[data-apply-submit]");
  const submitLabel = submit.querySelector("[data-submit-label]");
  const cancel = form.querySelector("[data-apply-cancel]");
  const sendingNote = form.querySelector("[data-sending-note]");
  const waitNote = form.querySelector("[data-wait-note]");
  const requiredControls = [...form.querySelectorAll("[required]")];
  const addressInputs = [...form.querySelectorAll("[data-address-input]")];

  function setSending(sending) {
    form.setAttribute("aria-busy", String(sending));
    fieldset.disabled = sending;
    submit.disabled = sending;
    if (sending) {
      submit.setAttribute("aria-busy", "true");
      cancel.setAttribute("aria-disabled", "true");
    } else {
      submit.removeAttribute("aria-busy");
      cancel.removeAttribute("aria-disabled");
    }
    submitLabel.textContent = sending ? "보내는 중…" : "신청서 제출";
    sendingNote.textContent = sending ? "신청서를 보내고 있습니다. 창을 닫지 말아 주세요." : "";
  }

  function waitBeforeRetry(seconds) {
    showToast(
      seconds
        ? `신청 요청이 너무 많습니다. ${seconds}초 후에 다시 시도해 주세요.`
        : "신청 요청이 너무 많습니다. 잠시 후 다시 시도해 주세요.",
      { kind: "error" },
    );
    if (!seconds) {
      return;
    }
    let secondsLeft = seconds;
    let timer = 0;
    const tick = () => {
      if (secondsLeft <= 0) {
        clearInterval(timer);
        submit.disabled = false;
        waitNote.hidden = true;
        return;
      }
      waitNote.textContent = `${secondsLeft}초 후에 다시 제출할 수 있습니다.`;
      secondsLeft -= 1;
    };
    submit.disabled = true;
    waitNote.hidden = false;
    tick();
    timer = setInterval(tick, RETRY_TICK_MS);
  }

  function showDone(application) {
    const detail = application.address_detail ? `, ${application.address_detail}` : "";
    const done = cloneTemplate("apply-done", {
      name: application.name,
      email: application.email,
      phone: application.phone,
      address: `(${application.postal_code}) ${application.address}${detail}`,
      contact_date: koreanDate(application.contact_date),
      created_at: koreanDateTime(application.created_at),
    });
    if (application.contact_date === seoulToday()) {
      done.querySelector("[data-reminder-note]").remove();
    }
    history.replaceState(null, "", form.dataset.doneUrl);
    form.replaceWith(done);
    document.querySelector("[data-course-label]").textContent = "신청한 교육";
    document.title = document.title.replace(FORM_HEADING, DONE_HEADING);
    for (const heading of document.querySelectorAll("[data-page-heading]")) {
      heading.textContent = DONE_HEADING;
    }
    done.querySelector("#apply-done-title").focus();
  }

  function payload() {
    return {
      ...Object.fromEntries(new FormData(form)),
      course: form.dataset.course,
      privacy_agreed: form.elements.namedItem("privacy_agreed").checked,
    };
  }

  async function send(event) {
    event.preventDefault();
    if (submit.disabled) {
      return;
    }
    const invalid = requiredControls.filter((control) => {
      const problem = problemOf(control);
      setFieldError(control, problem);
      return problem;
    });
    if (invalid.length > 0) {
      invalid[0].focus();
      showToast(errorSummary(invalid.length), { kind: "error" });
      return;
    }
    const body = payload();
    hideToast();
    setSending(true);
    try {
      showDone(await request(APPLY_API, { method: "POST", body }));
    } catch (error) {
      setSending(false);
      if (error.kind === "invalid") {
        const unmatched = showFieldErrors(form, error.fields);
        showToast(unmatched[0] ?? errorSummary(Object.keys(error.fields).length), { kind: "error" });
      } else if (error.kind === "throttled") {
        waitBeforeRetry(error.retryAfter);
      }
    }
  }

  function findAddress() {
    if (!window.kakao?.Postcode) {
      for (const input of addressInputs) {
        input.readOnly = false;
      }
      showToast("우편번호 검색을 불러오지 못했습니다. 우편번호와 주소를 직접 입력해 주세요.", {
        kind: "error",
      });
      addressInputs[0].focus();
      return;
    }
    new window.kakao.Postcode({
      oncomplete(data) {
        const selected = data.userSelectedType === "J" ? data.jibunAddress : data.roadAddress;
        form.elements.namedItem("postal_code").value = data.zonecode;
        form.elements.namedItem("address").value = selected || data.address;
        for (const input of addressInputs) {
          setFieldError(input, "");
        }
        form.elements.namedItem("address_detail").focus();
      },
    }).open({ popupKey: "apply-postcode" });
  }

  form.addEventListener("focusout", (event) => {
    if (event.target.matches("[required]:not([type=checkbox], [readonly])")) {
      setFieldError(event.target, problemOf(event.target));
    }
  });
  form.addEventListener("input", (event) => {
    if (event.target.getAttribute("aria-invalid") === "true") {
      setFieldError(event.target, problemOf(event.target));
    }
  });
  form.addEventListener("change", (event) => {
    if (event.target.type === "checkbox" && event.target.required) {
      setFieldError(event.target, problemOf(event.target));
    }
  });
  form.addEventListener("submit", send);
  form.querySelector("[data-postcode]").addEventListener("click", findAddress);
  cancel.addEventListener("click", (event) => {
    if (cancel.hasAttribute("aria-disabled")) {
      event.preventDefault();
    }
  });
}

if (form) {
  setUpApplyForm();
}
