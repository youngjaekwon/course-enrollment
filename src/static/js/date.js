const WEEKDAYS = "일월화수목금토";

export function seoulToday() {
  return new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Seoul" }).format(new Date());
}

function currentSeoulYear() {
  return Number(seoulToday().slice(0, 4));
}

export function koreanDate(isoDate, { omitCurrentYear = false } = {}) {
  const [year, month, day] = isoDate.slice(0, 10).split("-").map(Number);
  const weekday = WEEKDAYS[new Date(Date.UTC(year, month - 1, day)).getUTCDay()];
  const monthDay = `${month}월 ${day}일(${weekday})`;
  return omitCurrentYear && year === currentSeoulYear() ? monthDay : `${year}년 ${monthDay}`;
}

export function koreanDateTime(seoulIsoDateTime) {
  return `${koreanDate(seoulIsoDateTime)} ${seoulIsoDateTime.slice(11, 16)}`;
}

export function numericDateTime(seoulIsoDateTime) {
  return seoulIsoDateTime ? `${seoulIsoDateTime.slice(0, 10)} ${seoulIsoDateTime.slice(11, 16)}` : "";
}
