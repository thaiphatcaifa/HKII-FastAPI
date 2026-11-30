// Đọc lịch học dạng "T2-T4 18:00", "T7 09:00", "CN". Dấu "-" là liệt kê ngày, không phải khoảng.
// Trả về số thứ theo Date.getDay(): 0 là Chủ nhật, 1 là Thứ Hai. Không đọc được ngày nào thì trả mảng rỗng.
export function scheduleWeekdays(schedule) {
  const days = [...String(schedule || '').toUpperCase().matchAll(/CN|T\s*([2-7])/g)].map((m) => (m[1] ? Number(m[1]) - 1 : 0))
  return [...new Set(days)].sort((a, b) => a - b)
}

export const weekdayOf = (isoDate) => new Date(`${isoDate}T00:00:00`).getDay()
