import React, { useId, useRef, useState } from 'react';
import firmaClaro from '../assets/logos/claro/estudIAmx-firma.svg';
import firmaOscuro from '../assets/logos/oscuro/estudIAmx-firma.svg';
import { TemaPreferido } from '../types/auth';
import { Icon } from './Icon';

interface LoginViewProps {
  theme: TemaPreferido;
  onToggleTheme: () => void;
  onSignIn: (email: string, password: string) => Promise<void>;
  initialMessage?: string | null;
}

export function LoginView({ theme, onToggleTheme, onSignIn, initialMessage }: LoginViewProps) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [emailError, setEmailError] = useState<string | null>(null);
  const [passwordError, setPasswordError] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(initialMessage ?? null);
  const [submitting, setSubmitting] = useState(false);

  const emailRef = useRef<HTMLInputElement>(null);
  const passwordRef = useRef<HTMLInputElement>(null);

  const emailId = useId();
  const emailErrorId = useId();
  const passwordId = useId();
  const passwordErrorId = useId();

  function validateEmail(value: string): string | null {
    const trimmed = value.trim();
    if (!trimmed) {
      return 'Escribe tu correo electrónico.';
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmed)) {
      return 'Escribe un correo electrónico válido.';
    }
    return null;
  }

  function validatePassword(value: string): string | null {
    if (!value) {
      return 'Escribe tu contraseña.';
    }
    return null;
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextEmailError = validateEmail(email);
    const nextPasswordError = validatePassword(password);

    setEmailError(nextEmailError);
    setPasswordError(nextPasswordError);
    setSubmitError(null);

    if (nextEmailError) {
      emailRef.current?.focus();
      return;
    }
    if (nextPasswordError) {
      passwordRef.current?.focus();
      return;
    }

    setSubmitting(true);
    try {
      await onSignIn(email.trim(), password);
    } catch (err) {
      const message =
        err instanceof Error && err.message.trim().length > 0
          ? err.message
          : 'No se pudo iniciar sesión. Verifica tus datos e intenta de nuevo.';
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
        <section className="auth-card" aria-labelledby="login-heading">
          <div>
            <h1 id="login-heading">Acceso al piloto</h1>
            <p className="small muted">
              Inicia sesión con el correo autorizado en la lista blanca de estudIAmx.
            </p>
          </div>

          {submitError && (
            <div className="notice-box" role="status" aria-live="polite">
              {submitError}
            </div>
          )}

          <form onSubmit={handleSubmit} noValidate>
            <div className="form-field">
              <label htmlFor={emailId}>Correo electrónico</label>
              <input
                ref={emailRef}
                id={emailId}
                name="email"
                type="email"
                autoComplete="email"
                autoCorrect="off"
                autoCapitalize="none"
                spellCheck={false}
                enterKeyHint="next"
                required
                value={email}
                aria-invalid={emailError ? 'true' : 'false'}
                aria-describedby={emailError ? emailErrorId : undefined}
                onChange={(e) => {
                  setEmail(e.target.value);
                  if (emailError) {
                    setEmailError(null);
                  }
                }}
                onBlur={() => {
                  if (email.length > 0) {
                    setEmailError(validateEmail(email));
                  }
                }}
              />
              {emailError && (
                <p id={emailErrorId} className="field-error">
                  {emailError}
                </p>
              )}
            </div>

            <div className="form-field">
              <label htmlFor={passwordId}>Contraseña</label>
              <input
                ref={passwordRef}
                id={passwordId}
                name="password"
                type="password"
                autoComplete="current-password"
                enterKeyHint="done"
                required
                value={password}
                aria-invalid={passwordError ? 'true' : 'false'}
                aria-describedby={passwordError ? passwordErrorId : undefined}
                onChange={(e) => {
                  setPassword(e.target.value);
                  if (passwordError) {
                    setPasswordError(null);
                  }
                }}
                onBlur={() => {
                  if (password.length > 0) {
                    setPasswordError(validatePassword(password));
                  }
                }}
              />
              {passwordError && (
                <p id={passwordErrorId} className="field-error">
                  {passwordError}
                </p>
              )}
            </div>

            <div className="auth-actions">
              <button type="submit" className="btn primary" disabled={submitting}>
                {submitting ? 'Verificando acceso…' : 'Iniciar sesión'}
              </button>
            </div>
          </form>
        </section>
      </main>
    </div>
  );
}
