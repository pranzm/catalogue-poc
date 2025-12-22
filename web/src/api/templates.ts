import axios from 'axios'

export async function fetchTemplates() {
  const res = await axios.get('/api/templates')
  return res.data.templates as { docId: string; name: string; updatedAt: number }[]
}

export async function fetchTemplate(docId: string) {
  const res = await axios.get(`/api/templates/${docId}`)
  return res.data.template || res.data
}

export async function applyTemplateRow(docId: string, datasetId: number, rowIndex: number, imageField?: string) {
  const res = await axios.post(`/api/template/${docId}/apply-row`, { datasetId, rowIndex, imageField })
  return res.data
}

export async function applyTemplateAll(docId: string, datasetId: number, rowIndexes?: number[], imageField?: string) {
  const res = await axios.post(`/api/template/${docId}/apply-all`, { datasetId, rowIndexes, imageField })
  return res.data
}
