export async function api(path, { token, method = 'GET', data, signal, binary = false } = {}) {
  const headers = {}
  if (token) headers.Authorization = `Bearer ${token}`
  if (data) headers['Content-Type'] = 'application/json'
  const response = await fetch(`/api/${path}`, {
    method, headers, signal, body: data ? JSON.stringify(data) : undefined,
  })
  if (response.status === 204) return null
  if (response.ok && binary) return response.blob()
  const payload = await response.json().catch(() => null)
  if (!response.ok) {
    const detail = typeof payload?.detail === 'string' ? payload.detail : null
    const error = new Error(detail || (response.status === 422
      ? 'Өрістердің дұрыс толтырылғанын тексеріңіз.'
      : 'Сұрау орындалмады. Қайталап көріңіз.'))
    error.status = response.status
    throw error
  }
  return payload
}
