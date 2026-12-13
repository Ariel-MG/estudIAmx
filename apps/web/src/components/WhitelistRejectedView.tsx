import firmaClaro from '../assets/logos/claro/estudIAmx-firma.svg';
import firmaOscuro from '../assets/logos/oscuro/estudIAmx-firma.svg';
import { TemaPreferido } from '../types/auth';
import { Icon } from './Icon';

interface WhitelistRejectedViewProps {
  theme: TemaPreferido;
  email: string;
  onToggleTheme: () => void;
  onSignOut: () => Promise<void>;
}

export function WhitelistRejectedView({
  theme,
  email,
  onToggleTheme,
  onSignOut,
}: WhitelistRejectedViewProps) {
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
        <section className="auth-card" aria-labelledby="whitelist-heading">
          <div>
            <h1 id="whitelist-heading">Acceso restringido al piloto</h1>
            <p className="small muted">
              {email
                ? `El correo ${email} no está en la lista blanca del piloto de estudIAmx.`
                : 'Este correo no está en la lista blanca del piloto de estudIAmx.'}
            </p>
          </div>

          <div className="notice-box" role="status">
            Solo los correos autorizados en la lista blanca del piloto pueden ingresar a la
            plataforma. Cierra sesión para intentar con otro correo autorizado.
          </div>

          <div className="auth-actions">
            <button type="button" className="btn primary" onClick={() => void onSignOut()}>
              Cerrar sesión
            </button>
          </div>
        </section>
      </main>
    </div>
  );
}
