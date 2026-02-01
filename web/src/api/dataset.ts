import axios from 'axios'

export async function uploadDataset(docId: string, file: File, name?: string) {
  const form = new FormData()
  form.append('file', file)
  if (name) form.append('name', name)
  const res = await axios.post(`/api/dataset/${docId}`, form, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
  return res.data as { datasetId: number; fields: string[]; rows: number }
}

export async function fetchDataset(datasetId: number) {
  const res = await axios.get(`/api/dataset/${datasetId}`)
  return res.data as { id: number; docId: string; name: string; fields: string[]; rows: any[] }
}

export async function deleteDatasetRow(datasetId: number, rowIndex: number) {
  const res = await axios.delete(`/api/dataset/${datasetId}/row/${rowIndex}`)
  return res.data as { status: string; rows: number }
}

export async function previewDataset(docId: string, file: File) {
  const form = new FormData()
  form.append('file', file)
  const res = await axios.post(`/api/dataset/preview?doc_id=${docId}`, form)
  return res.data as { tempId: string; fields: string[]; rows: any[]; totalRows: number }
}

export async function finalizeDataset(docId: string, tempId: string, selectedIndices: number[], name: string) {
  const res = await axios.post('/api/dataset/finalize', {
    docId,
    tempId,
    selectedIndices,
    name
  })
  return res.data as { datasetId: number; fields: string[]; rows: number }
}
