import { act, renderHook } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { useColumnVisibility, type ColumnDef } from '../useColumnVisibility';

interface RowDemo {
  id: string;
  nombre: string;
  extra: string;
}

const COLUMNS: ColumnDef<RowDemo>[] = [
  { key: 'id', label: 'ID', always: true, render: (r) => r.id },
  { key: 'nombre', label: 'Nombre', defaultVisible: true, render: (r) => r.nombre },
  { key: 'extra', label: 'Extra', defaultVisible: false, render: (r) => r.extra },
];

const STORAGE_KEY = 'test:col-visibility';

describe('useColumnVisibility', () => {
  beforeEach(() => {
    localStorage.clear();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('inicializa con defaults respetando always y defaultVisible', () => {
    const { result } = renderHook(() => useColumnVisibility(STORAGE_KEY, COLUMNS));

    expect(result.current.visible).toEqual({
      id: true,
      nombre: true,
      extra: false,
    });
    expect(result.current.isVisible('id')).toBe(true);
    expect(result.current.isVisible('nombre')).toBe(true);
    expect(result.current.isVisible('extra')).toBe(false);
  });

  it('carga estado guardado, fuerza columnas always, descarta obsoletas y usa default para nuevas', () => {
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({ id: false, nombre: false, obsoleta: true }),
    );

    const { result } = renderHook(() => useColumnVisibility(STORAGE_KEY, COLUMNS));

    expect(result.current.visible).toEqual({
      id: true,
      nombre: false,
      extra: false,
    });
  });

  it('hace fallback limpio a defaults cuando localStorage contiene JSON inválido', () => {
    localStorage.setItem(STORAGE_KEY, '{json-invalido');

    const { result } = renderHook(() => useColumnVisibility(STORAGE_KEY, COLUMNS));

    expect(result.current.visible).toEqual({
      id: true,
      nombre: true,
      extra: false,
    });
  });

  it('toggle alterna columnas opcionales, ignora always/inexistentes y tolera errores de setItem', () => {
    const { result } = renderHook(() => useColumnVisibility(STORAGE_KEY, COLUMNS));

    act(() => {
      result.current.toggle('extra');
    });
    expect(result.current.isVisible('extra')).toBe(true);
    expect(JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '{}')).toMatchObject({
      id: true,
      nombre: true,
      extra: true,
    });

    act(() => {
      result.current.toggle('id');
      result.current.toggle('no-existe');
    });
    expect(result.current.isVisible('id')).toBe(true);

    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new Error('QuotaExceededError');
    });
    act(() => {
      result.current.toggle('nombre');
    });
    expect(result.current.isVisible('nombre')).toBe(false);
  });
});
