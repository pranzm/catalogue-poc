import axios from 'axios'

export async function exportPdf(docId: string, tpl: any, pages?: number[]) {
  const payload: any = { tpl }
  if (pages && pages.length) payload.selectedPages = pages
  const res = await axios.post(`/api/export/${docId}`, payload, { responseType: 'blob' })
  const blob = new Blob([res.data], { type: 'application/pdf' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  const suffix = pages && pages.length ? `_p${pages.join('-')}` : ''
  a.href = url
  a.download = `${docId}${suffix}.pdf`
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}
