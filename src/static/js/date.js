const WEEKDAYS = "일월화수목금토";

function currentSeoulYear() {
  return Number(new Intl.DateTimeFormat("en", { timeZone: "Asia/Seoul", year: "numeric" }).format(new Date()));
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
