import axios from 'axios'

export async function fetchTemplates() {
  const res = await axios.get('/api/templates')
  return res.data.templates as { docId: string; name: string; updatedAt: number }[]
}

export async function fetchTemplate(docId: string) {
  const res = await axios.get(`/api/templates/${docId}`)
  return res.data.template || res.data
}

export async function applyTemplateRow(docId: string, datasetId: number, rowIndex: number) {
  const res = await axios.post(`/api/template/${docId}/apply-row`, { datasetId, rowIndex })
  return res.data
}
