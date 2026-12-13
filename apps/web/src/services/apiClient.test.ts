import { describe, expect, it, vi } from 'vitest';
import { createApiClient } from './apiClient';
import { ApiError } from '../types/auth';

describe('createApiClient', () => {
  it('fetches /api/v1/me with Bearer token and returns AspirantePerfil', async () => {
    const profile = {
      aspirante_id: 'asp-1',
      email: 'mafer@estudiamx.test',
      nombre: 'Mafer',
      tema_preferido: 'claro' as const,
      rol: 'aspirante',
    };
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify(profile), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    );

    const client = createApiClient('http://localhost:8000/', fetchMock);
    const result = await client.getMe('tok-123');

    expect(fetchMock).toHaveBeenCalledWith('http://localhost:8000/api/v1/me', {
      method: 'GET',
      headers: { Authorization: 'Bearer tok-123' },
    });
    expect(result).toEqual(profile);
  });

  it('throws ApiError with status 403 when email is not whitelisted', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ detail: 'Correo fuera de la lista blanca' }), {
        status: 403,
        headers: { 'Content-Type': 'application/json' },
      }),
    );

    const client = createApiClient('http://localhost:8000', fetchMock);
    await expect(client.getMe('tok-403')).rejects.toMatchObject({
      name: 'ApiError',
      status: 403,
      detail: 'Correo fuera de la lista blanca',
    } satisfies Partial<ApiError>);
  });

  it('sends PATCH /api/v1/me with tema_preferido', async () => {
    const updated = {
      aspirante_id: 'asp-1',
      email: 'mafer@estudiamx.test',
      nombre: 'Mafer',
      tema_preferido: 'oscuro' as const,
      rol: 'aspirante',
    };
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify(updated), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    );

    const client = createApiClient('http://localhost:8000', fetchMock);
    const result = await client.updateTheme('tok-123', 'oscuro');

    expect(fetchMock).toHaveBeenCalledWith('http://localhost:8000/api/v1/me', {
      method: 'PATCH',
      headers: {
        Authorization: 'Bearer tok-123',
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ tema_preferido: 'oscuro' }),
    });
    expect(result.tema_preferido).toBe('oscuro');
  });
});
