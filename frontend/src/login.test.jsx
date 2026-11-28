import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { Login } from './main'

afterEach(() => { cleanup(); vi.unstubAllGlobals() })

test('logs in via the API with the entered credentials', async () => {
  const fetch = vi.fn().mockResolvedValue({
    ok: true, status: 200, json: async () => ({ token: 'test-token', user: { name: 'Студент' } }),
  })
  vi.stubGlobal('fetch', fetch)
  const onLogin = vi.fn()
  render(<Login onLogin={onLogin} />)
  fireEvent.change(screen.getByLabelText('Логин немесе email'), { target: { value: 'student@example.test' } })
  fireEvent.change(screen.getByLabelText('Құпиясөз'), { target: { value: 'workflow-test-only' } })
  fireEvent.click(screen.getByRole('button', { name: 'Кіру', exact: true }))
  await waitFor(() => expect(onLogin).toHaveBeenCalledWith({ token: 'test-token', user: { name: 'Студент' } }))
  expect(fetch).toHaveBeenCalledWith('/api/auth/login', expect.objectContaining({
    method: 'POST', body: JSON.stringify({ identifier: 'student@example.test', password: 'workflow-test-only' }),
  }))
})

test('holds duplicate sign-in submissions and shows the rate-limit message', async () => {
  let complete
  const fetch = vi.fn(() => new Promise(resolve => { complete = resolve }))
  vi.stubGlobal('fetch', fetch)
  const onLogin = vi.fn()
  render(<Login onLogin={onLogin} />)
  fireEvent.change(screen.getByLabelText('Логин немесе email'), { target: { value: 'student' } })
  const password = screen.getByLabelText('Құпиясөз')
  fireEvent.change(password, { target: { value: 'workflow-test-only' } })
  fireEvent.submit(password.form)
  fireEvent.submit(password.form)
  expect(fetch).toHaveBeenCalledTimes(1)
  complete({ ok: false, status: 429, json: async () => ({ detail: 'Сұрау тым көп.' }) })
  expect((await screen.findByRole('alert')).textContent).toBe('Сұрау тым көп.')
  expect(onLogin).not.toHaveBeenCalled()
})
