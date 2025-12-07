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
