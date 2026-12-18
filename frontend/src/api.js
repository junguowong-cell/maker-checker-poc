const BASE_URL = '/api/v1/applications'

export async function request(role, path = '', options = {}) {
  const { method = 'GET', data, signal } = options
  const headers = { 'X-User-Role': role, Accept: 'application/json' }
  if (data !== undefined) headers['Content-Type'] = 'application/json'
  let response
  try {
    response = await fetch(BASE_URL + path, {
      method, headers, signal,
      body: data === undefined ? undefined : JSON.stringify(data),
    })
  } catch (error) {
    if (error.name === 'AbortError') throw error
    throw new Error('Cannot reach the backend. Ensure FastAPI is running.')
  }
  let result
  try {
    result = await response.json()
  } catch {
    throw new Error('The server returned an invalid response. Check FastAPI and the Vite proxy.')
  }
  if (!response.ok) throw new Error(result.error || 'Request failed.')
  return result
}
