import { useState } from 'react'
import { Plus, Save } from 'lucide-react'
import { api } from '../api'
import { useToast } from './feedback'
import { Badge, ErrorBox, Field, Loading, Spinner, money, useAsync } from './ui'
import { tx } from '../i18n'

// Một dòng bảng giá: đơn giá mỗi buổi x số buổi + học liệu
function PriceRow({ row, onSaved }) {
  const toast = useToast()
  const [form, setForm] = useState({
    unit_price: row.unit_price ?? '',
    sessions: row.sessions ?? '',
    materials_fee: row.materials_fee ?? 0,
  })
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })
  const total = Number(form.unit_price) * Number(form.sessions) + Number(form.materials_fee || 0)

  const save = async () => {
    setBusy(true)
    try {
      await api.put(`/tuition/prices/${row.class_id}`, {
        unit_price: Number(form.unit_price),
        sessions: Number(form.sessions),
        materials_fee: Number(form.materials_fee || 0),
      })
      toast.success(tx('Đã lưu giá lớp {0}.', [row.class_code]))
      onSaved()
    } catch (err) {
      toast.error(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <tr>
      <td className="td">
        <div className="font-semibold text-slate-900">{row.class_code}</div>
        <div className="text-xs text-slate-500">{row.class_name}</div>
      </td>
      {[
        ['unit_price', tx('Đơn giá mỗi buổi')],
        ['sessions', tx('Số buổi')],
        ['materials_fee', tx('Học liệu')],
      ].map(([key, label]) => (
        <td key={key} className="td">
          <input
            className="input !w-32"
            type="number"
            min="0"
            value={form[key]}
            onChange={set(key)}
            aria-label={tx('{0} lớp {1}', [label, row.class_code])}
          />
        </td>
      ))}
      <td className="td whitespace-nowrap font-semibold tabular-nums">
        {row.total === null && !form.unit_price ? <Badge tone="amber">{tx('Chưa có giá')}</Badge> : money(total)}
      </td>
      <td className="td text-right">
        <button className="btn-ghost btn-sm" onClick={save} disabled={busy || !(Number(form.unit_price) > 0 && Number(form.sessions) > 0)}>
          {busy ? <Spinner /> : <Save className="h-4 w-4" />}{tx('Lưu')}</button>
      </td>
    </tr>
  )
}

function PromoList({ promos, reload }) {
  const toast = useToast()
  const [form, setForm] = useState({ code: '', percent: '', description: '' })
  const [error, setError] = useState('')
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  const run = async (fn) => {
    setError('')
    try {
      await fn()
      await reload()
    } catch (err) {
      setError(err.message)
    }
  }
  const add = (e) => {
    e.preventDefault()
    run(async () => {
      await api.post('/tuition/promos', {
        code: form.code,
        percent: Number(form.percent),
        description: form.description.trim() || null,
      })
      toast.success(tx('Đã thêm mã khuyến mãi.'))
      setForm({ code: '', percent: '', description: '' })
    })
  }

  return (
    <div className="space-y-3">
      <h3 className="font-semibold text-slate-900">{tx('Mã khuyến mãi')}</h3>
      <ul className="flex flex-wrap gap-2">
        {promos.map((p) => (
          <li key={p.id} className="flex max-w-full flex-wrap items-center gap-2 rounded-xl border border-slate-200 px-3 py-2 text-sm">
            <b className="tabular-nums">{p.code}</b>
            <span className="text-slate-600">{tx('giảm ')}{p.percent}%{p.description ? ` · ${p.description}` : ''}
            </span>
            <Badge tone={p.is_active ? 'green' : 'gray'}>{p.is_active ? tx('Đang dùng') : tx('Đã ngừng')}</Badge>
            <button
              type="button"
              className="btn-ghost btn-sm"
              onClick={() => run(() => api.patch(`/tuition/promos/${p.id}`, { is_active: !p.is_active }))}
            >
              {p.is_active ? tx('Ngừng') : tx('Bật lại')}
            </button>
          </li>
        ))}
      </ul>
      <form onSubmit={add} className="flex flex-wrap items-end gap-3">
        <Field label={tx('Mã mới')}>
          <input className="input !w-40 uppercase" value={form.code} onChange={set('code')} required minLength={3} maxLength={32} />
        </Field>
        <Field label={tx('Giảm (%)')}>
          <input className="input !w-24" type="number" min="1" max="90" value={form.percent} onChange={set('percent')} required />
        </Field>
        <Field label={tx('Điều kiện')}>
          <input className="input !w-64" value={form.description} onChange={set('description')} placeholder={tx('Ví dụ: ưu đãi khai giảng')} />
        </Field>
        <button className="btn-ghost">
          <Plus className="h-4 w-4" />{tx('Thêm mã')}</button>
      </form>
      <ErrorBox message={error} />
    </div>
  )
}

export default function PriceSettings({ onChanged }) {
  const prices = useAsync(() => api.get('/tuition/prices'), [])
  const promos = useAsync(() => api.get('/tuition/promos'), [])
  const reload = async () => {
    await Promise.all([prices.reload(), promos.reload()])
    onChanged?.()
  }
  if (prices.loading || promos.loading) return <Loading />
  return (
    <div className="card mb-6 animate-pop-in space-y-5">
      <div>
        <h2 className="font-semibold text-slate-900">{tx('Bảng giá niêm yết')}</h2>
        <p className="text-sm text-slate-500">{tx('Học phí = đơn giá mỗi buổi × số buổi + học liệu, trừ phần trăm của mã khuyến mãi.')}</p>
      </div>
      <ErrorBox message={prices.error || promos.error} />
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead className="border-b border-slate-200">
            <tr>
              <th className="th">{tx('Lớp')}</th>
              <th className="th">{tx('Đơn giá mỗi buổi')}</th>
              <th className="th">{tx('Số buổi')}</th>
              <th className="th">{tx('Học liệu')}</th>
              <th className="th">{tx('Học phí')}</th>
              <th className="th" />
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {(prices.data || []).map((row) => (
              <PriceRow key={`${row.class_id}-${row.total}`} row={row} onSaved={reload} />
            ))}
          </tbody>
        </table>
      </div>
      <PromoList promos={promos.data || []} reload={reload} />
    </div>
  )
}
