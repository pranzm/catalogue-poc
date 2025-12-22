import axios from 'axios'

type ExportOptions = {
  pages?: number[]
  datasetId?: number
  rows?: number[]
}

export async function exportPdf(docId: string, tpl: any, opts?: ExportOptions) {
  const payload: any = { tpl }
  if (opts?.pages?.length) payload.selectedPages = opts.pages
  if (opts?.datasetId) payload.datasetId = opts.datasetId
  if (opts?.rows?.length) payload.rows = opts.rows
  const res = await axios.post(`/api/export/${docId}`, payload, { responseType: 'blob' })
  const blob = new Blob([res.data], { type: 'application/pdf' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  const parts = []
  if (opts?.datasetId) parts.push(`ds${opts.datasetId}`)
  if (opts?.pages?.length) parts.push(`p${opts.pages.join('-')}`)
  const suffix = parts.length ? `_${parts.join('_')}` : ''
  a.href = url
  a.download = `${docId}${suffix}.pdf`
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}
