import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { api, result, type Schema } from '../lib/api'
import { ActionForm, Badge, Field, Load, Page, Panel, str, Table } from '../components/ui'

export type OptionKind = 'HISTORY' | 'SYMPTOM' | 'GROUP'
export const optionTitles = { HISTORY: 'سوابق بیماری', SYMPTOM: 'علائم بیماری', GROUP: 'گروه‌های توصیه' }
export function useClinicalOptions(kind: OptionKind, all = false) {
  return useQuery({ queryKey: ['clinical-options', kind, all], queryFn: ({ signal }) =>
    result(api.GET('/api/v1/clinical-options/{kind}', { signal, params: { path: { kind }, query: { active_only: !all } } })) })
}
export function ClinicalOptions() {
  const raw = useParams().kind
  const kind = (Object.keys(optionTitles) as OptionKind[]).find((key) => key === raw)
  return kind ? <OptionsEditor key={kind} kind={kind}/> : <Page title="گروه نامعتبر"><Link to="/admin/settings">تنظیمات مطب</Link></Page>
}
function OptionsEditor({ kind }: { kind: OptionKind }) {
  const cache = useQueryClient()
  const rows = useClinicalOptions(kind, true)
  const [editing, setEditing] = useState<Schema<'ClinicalOptionResponse'>>()
  const refresh = () => cache.invalidateQueries({ queryKey: ['clinical-options', kind] })
  return <Page title={optionTitles[kind]} actions={<Link className="btn secondary" to="/admin/settings">تنظیمات مطب</Link>}>
    <Panel title={editing ? 'ویرایش مورد' : 'افزودن مورد'}>
      <ActionForm key={editing?.id ?? 'new'} run={async (form) => {
        const body = { name: str(form, 'name'), active: form.has('active') }
        if (editing) await result(api.PUT('/api/v1/clinical-options/{kind}/{option_id}', { params: { path: { kind, option_id: editing.id } }, body }))
        else await result(api.POST('/api/v1/clinical-options/{kind}', { params: { path: { kind } }, body }))
        await refresh(); setEditing(undefined)
      }} button="ذخیره">
        <Field label="عنوان"><input name="name" required maxLength={120} defaultValue={editing?.name ?? ''}/></Field>
        <label className="check"><input type="checkbox" name="active" defaultChecked={editing?.active ?? true}/> فعال</label>
      </ActionForm>
      {editing && <button className="btn secondary" onClick={() => setEditing(undefined)}>انصراف</button>}
    </Panel>
    <Panel title="موارد ثبت‌شده"><Load query={rows}>{(items) => <Table headings={['عنوان', 'وضعیت', 'عملیات']} rows={items.map((item) => ({
      key: item.id, cells: [item.name, <Badge value={item.active ? 'فعال' : 'غیرفعال'}/>, <div className="actions">
        <button className="text-link" onClick={() => setEditing(item)}>ویرایش</button>
        {item.active && <ActionForm button="حذف" run={async () => {
          if (!confirm('این مورد از فهرست انتخاب حذف شود؟')) return
          await result(api.DELETE('/api/v1/clinical-options/{kind}/{option_id}', { params: { path: { kind, option_id: item.id } } }))
          await refresh()
        }}/>}</div>],
    }))}/>}</Load></Panel>
  </Page>
}
export function OptionChecks({ title, options, values, change }: {
  title: string; options: { name: string }[]; values: string[]; change: (values: string[]) => void
}) {
  const [custom, setCustom] = useState('')
  const names = options.map((item) => item.name)
  return <section className="form-section"><h3>{title}</h3><div className="actions">
    {names.map((name) => <label key={name} className="check"><input type="checkbox" checked={values.includes(name)}
      onChange={(event) => change(event.target.checked ? [...values, name] : values.filter((value) => value !== name))}/>{name}</label>)}
  </div>
    {values.filter((value) => !names.includes(value)).map((value) => <div className="actions" key={value}>{value}
      <button type="button" className="text-link" onClick={() => change(values.filter((item) => item !== value))}>حذف</button></div>)}
    <Field label="مورد اختصاصی بیمار"><input value={custom} maxLength={200} onChange={(event) => setCustom(event.target.value)}/></Field>
    <button type="button" className="btn secondary small" disabled={!custom.trim()} onClick={() => {
      if (!values.includes(custom.trim())) change([...values, custom.trim()])
      setCustom('')
    }}>افزودن مورد</button>
  </section>
}
