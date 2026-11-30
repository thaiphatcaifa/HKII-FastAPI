// Đổi ngôn ngữ giao diện Việt / Anh. Chữ trong mã vẫn là tiếng Việt và bọc bằng tx(...); chế độ tiếng Anh tra
// bản dịch trong i18n-en.js, thiếu thì giữ nguyên tiếng Việt. Đổi ngôn ngữ thì tải lại trang.
// Nội dung do máy chủ soạn (lý do rủi ro, nhận xét, email) vẫn là tiếng Việt.
import en from './i18n-en'

const KEY = 'hkii_lang'

const stored = () => {
  try {
    return localStorage.getItem(KEY)
  } catch {
    return null
  }
}

export const lang = stored() === 'en' ? 'en' : 'vi'
export const locale = lang === 'en' ? 'en-GB' : 'vi-VN'
if (typeof document !== 'undefined') document.documentElement.lang = lang

export function tx(text, values = []) {
  const found = lang === 'en' ? en[text] ?? text : text
  return values.length ? found.replace(/\{(\d+)\}/g, (_, i) => values[i] ?? '') : found
}

// Lý do cảnh báo và căn cứ quy tắc do máy chủ soạn theo mẫu cố định nên dịch được theo mẫu
const SERVER_PATTERNS = [
  [/^Chuyên cần rất thấp \((.+)\)$/, 'Very low attendance ($1)'],
  [/^Chuyên cần thấp \((.+)\)$/, 'Low attendance ($1)'],
  [/^Vắng liên tiếp (\d+) buổi gần nhất$/, 'Absent $1 lessons in a row'],
  [/^Vắng 2 buổi liên tiếp gần nhất$/, 'Absent 2 lessons in a row'],
  [/^Hay đi trễ \((\d+)\/(\d+) buổi\)$/, 'Often late ($1/$2 lessons)'],
  [/^Điểm trung bình rất thấp \((.+)\)$/, 'Very low average ($1)'],
  [/^Điểm trung bình thấp \((.+)\)$/, 'Low average ($1)'],
  [/^Điểm gần nhất thấp hơn các bài trước (.+) điểm$/, 'Latest score $1 points below earlier ones'],
  [/^Vắng buổi (\d+) \(.*\)$/, 'Missed lesson $1'],
  [/^Đi trễ buổi (\d+) \(.*\)$/, 'Late for lesson $1'],
]

export function txServer(text) {
  if (lang !== 'en') return text
  const hit = SERVER_PATTERNS.find(([pattern]) => pattern.test(text))
  return hit ? text.replace(hit[0], hit[1]) : text
}

export function switchLanguage() {
  try {
    localStorage.setItem(KEY, lang === 'en' ? 'vi' : 'en')
  } catch {
    return
  }
  window.location.reload()
}
