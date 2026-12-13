import React, { useId, useRef, useState } from 'react';
import firmaClaro from '../assets/logos/claro/estudIAmx-firma.svg';
import firmaOscuro from '../assets/logos/oscuro/estudIAmx-firma.svg';
import { TemaPreferido } from '../types/auth';
import { Icon } from './Icon';

const LONGITUD_MINIMA = 8;

interface DefinirPasswordViewProps {
  theme: TemaPreferido;
  email: string;
  onToggleTheme: () => void;
  onDefinirPassword: (password: string) => Promise<void>;
  onSignOut: () => void;
}

/**
 * Primer acceso con contraseña temporal: el Aspirante define la suya antes de entrar.
 */
export function DefinirPasswordView({
  theme,
  email,
  onToggleTheme,
  onDefinirPassword,
  onSignOut,
}: DefinirPasswordViewProps) {
  const [password, setPassword] = useState('');
  const [confirmacion, setConfirmacion] = useState('');
  const [passwordError, setPasswordError] = useState<string | null>(null);
  const [confirmacionError, setConfirmacionError] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const passwordRef = useRef<HTMLInputElement>(null);
  const confirmacionRef = useRef<HTMLInputElement>(null);

  const passwordId = useId();
  const passwordHintId = useId();
  const passwordErrorId = useId();
  const confirmacionId = useId();
  const confirmacionErrorId = useId();

  function validarPassword(value: string): string | null {
    if (value.length < LONGITUD_MINIMA) {
      return `Usa al menos ${LONGITUD_MINIMA} caracteres.`;
    }
    return null;
  }

  function validarConfirmacion(value: string): string | null {
    if (value !== password) {
      return 'Las contraseñas no coinciden.';
    }
    return null;
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextPasswordError = validarPassword(password);
    const nextConfirmacionError = nextPasswordError ? null : validarConfirmacion(confirmacion);

    setPasswordError(nextPasswordError);
    setConfirmacionError(nextConfirmacionError);
    setSubmitError(null);

    if (nextPasswordError) {
      passwordRef.current?.focus();
      return;
    }
    if (nextConfirmacionError) {
      confirmacionRef.current?.focus();
      return;
    }

    setSubmitting(true);
    try {
      await onDefinirPassword(password);
    } catch (err) {
      const message =
        err instanceof Error && err.message.trim().length > 0
          ? err.message
          : 'No se pudo guardar tu contraseña. Intenta de nuevo.';
      setSubmitError(message);
    } finally {
      setSubmitting(false);
    }
  }

  const firmaSrc = theme === 'oscuro' ? firmaOscuro : firmaClaro;
  const themeLabel = theme === 'claro' ? 'Cambiar a tema oscuro' : 'Cambiar a tema claro';

  return (
    <div className="auth-page">
      <header className="auth-topbar">
        <img src={firmaSrc} alt="estudIAmx" className="auth-logo" />
        <button
          type="button"
          className="btn icon"
          onClick={onToggleTheme}
          aria-label={themeLabel}
        >
          <Icon name={theme === 'claro' ? 'moon' : 'sun'} />
        </button>
      </header>

      <main className="auth-main">
        <section className="auth-card" aria-labelledby="definir-password-heading">
          <div>
            <h1 id="definir-password-heading">Crea tu contraseña</h1>
            <p className="small muted">
              Entraste con una contraseña temporal. Define la tuya para seguir.
            </p>
          </div>

          {submitError && (
            <div className="notice-box" role="status" aria-live="polite">
              {submitError}
            </div>
          )}

          <form onSubmit={handleSubmit} noValidate>
            {/* Permite que el gestor de contraseñas asocie la nueva clave a esta cuenta. */}
            <input
              type="email"
              name="username"
              autoComplete="username"
              value={email}
              readOnly
              hidden
            />

            <div className="form-field">
              <label htmlFor={passwordId}>Nueva contraseña</label>
              <input
                ref={passwordRef}
                id={passwordId}
                name="new-password"
                type="password"
                autoComplete="new-password"
                enterKeyHint="next"
                minLength={LONGITUD_MINIMA}
                required
                value={password}
                aria-invalid={passwordError ? 'true' : 'false'}
                aria-describedby={passwordError ? passwordErrorId : passwordHintId}
                onChange={(e) => {
                  setPassword(e.target.value);
                  if (passwordError) {
                    setPasswordError(null);
                  }
                }}
              />
              {passwordError ? (
                <p id={passwordErrorId} className="field-error">
                  {passwordError}
                </p>
              ) : (
                <p id={passwordHintId} className="small muted">
                  Mínimo {LONGITUD_MINIMA} caracteres.
                </p>
              )}
            </div>

            <div className="form-field">
              <label htmlFor={confirmacionId}>Confirma la contraseña</label>
              <input
                ref={confirmacionRef}
                id={confirmacionId}
                name="confirm-password"
                type="password"
                autoComplete="new-password"
                enterKeyHint="done"
                required
                value={confirmacion}
                aria-invalid={confirmacionError ? 'true' : 'false'}
                aria-describedby={confirmacionError ? confirmacionErrorId : undefined}
                onChange={(e) => {
                  setConfirmacion(e.target.value);
                  if (confirmacionError) {
                    setConfirmacionError(null);
                  }
                }}
              />
              {confirmacionError && (
                <p id={confirmacionErrorId} className="field-error">
                  {confirmacionError}
                </p>
              )}
            </div>

            <div className="auth-actions">
              <button type="submit" className="btn primary" disabled={submitting}>
                {submitting ? 'Guardando…' : 'Guardar contraseña'}
              </button>
              <button type="button" className="btn" onClick={onSignOut}>
                Cerrar sesión
              </button>
            </div>
          </form>
        </section>
      </main>
    </div>
  );
}
