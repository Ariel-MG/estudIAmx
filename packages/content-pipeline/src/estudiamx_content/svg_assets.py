"""Generadores determinísticos de SVG seguros (modo claro y oscuro) para Reactivos."""

from __future__ import annotations


def svg_recta_cartesiana(pendiente: int, ordenada: int, titulo: str = "Recta en el plano cartesiano") -> str:
    """Genera una gráfica cartesiana determinística de y = m*x + b."""
    # Mapeo lineal: x en [-5, 5] -> [30, 270]; y en [-5, 5] -> [210, 30]
    def px(x: float) -> float:
        return 150.0 + x * 24.0

    def py(y: float) -> float:
        return 120.0 - y * 18.0

    # Dos puntos visibles dentro del rango
    pts: list[tuple[float, float]] = []
    for x in (-4, -3, -2, -1, 0, 1, 2, 3, 4):
        y = pendiente * x + ordenada
        if -5 <= y <= 5:
            pts.append((x, y))
    if len(pts) < 2:
        pts = [(-2, max(-5, min(5, pendiente * -2 + ordenada))), (2, max(-5, min(5, pendiente * 2 + ordenada)))]

    x1, y1 = pts[0]
    x2, y2 = pts[-1]
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 240" role="img" aria-label="{titulo}">'
        f"<title>{titulo}</title>"
        '<g stroke="currentColor" stroke-opacity="0.18" stroke-width="1">'
        '<line x1="30" y1="66" x2="270" y2="66"/><line x1="30" y1="174" x2="270" y2="174"/>'
        '<line x1="78" y1="30" x2="78" y2="210"/><line x1="222" y1="30" x2="222" y2="210"/>'
        "</g>"
        '<g stroke="currentColor" stroke-width="1.5">'
        '<line x1="24" y1="120" x2="276" y2="120"/><line x1="150" y1="24" x2="150" y2="216"/>'
        "</g>"
        f'<line x1="{px(x1):.1f}" y1="{py(y1):.1f}" x2="{px(x2):.1f}" y2="{py(y2):.1f}" '
        'stroke="var(--accent-primary, #1f6f78)" stroke-width="2.5"/>'
        f'<circle cx="{px(0):.1f}" cy="{py(ordenada):.1f}" r="4" fill="var(--accent-primary, #1f6f78)"/>'
        f'<text x="268" y="114" fill="currentColor" font-size="11">x</text>'
        f'<text x="156" y="34" fill="currentColor" font-size="11">y</text>'
        f'<text x="{px(0) + 7:.1f}" y="{py(ordenada) - 6:.1f}" fill="currentColor" font-size="11">(0, {ordenada})</text>'
        "</svg>"
    )


def svg_triangulo_rectangulo(cateto_op: int, cateto_ady: int, hipotenusa: str, titulo: str = "Triángulo rectángulo") -> str:
    """Genera un triángulo rectángulo etiquetado para trigonometría o Pitágoras."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 200" role="img" aria-label="{titulo}">'
        f"<title>{titulo}</title>"
        '<polygon points="50,165 240,165 240,45" fill="var(--accent-primary, #1f6f78)" fill-opacity="0.10" '
        'stroke="currentColor" stroke-width="2"/>'
        '<rect x="224" y="149" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.5"/>'
        '<path d="M 86,165 A 36,36 0 0 0 80,146" fill="none" stroke="var(--accent-primary, #1f6f78)" stroke-width="2"/>'
        '<text x="92" y="156" fill="currentColor" font-size="12">θ</text>'
        f'<text x="135" y="185" fill="currentColor" font-size="12">{cateto_ady}</text>'
        f'<text x="248" y="110" fill="currentColor" font-size="12">{cateto_op}</text>'
        f'<text x="122" y="96" fill="var(--accent-primary, #1f6f78)" font-size="12">{hipotenusa}</text>'
        "</svg>"
    )


def svg_diagrama_fuerzas(masa_kg: int, fuerza_n: int, friccion_n: int = 0) -> str:
    """Diagrama de cuerpo libre sobre superficie horizontal."""
    friccion_svg = ""
    if friccion_n > 0:
        friccion_svg = (
            '<line x1="115" y1="115" x2="55" y2="115" stroke="currentColor" stroke-width="2.2"/>'
            '<polygon points="55,115 65,110 65,120" fill="currentColor"/>'
            f'<text x="48" y="104" fill="currentColor" font-size="11">f = {friccion_n} N</text>'
        )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 180" role="img" aria-label="Diagrama de cuerpo libre">'
        "<title>Diagrama de cuerpo libre</title>"
        '<line x1="25" y1="145" x2="295" y2="145" stroke="currentColor" stroke-width="1.5"/>'
        '<rect x="115" y="85" width="70" height="60" rx="4" fill="var(--accent-primary, #1f6f78)" '
        'fill-opacity="0.12" stroke="currentColor" stroke-width="2"/>'
        f'<text x="132" y="120" fill="currentColor" font-size="12">{masa_kg} kg</text>'
        '<line x1="185" y1="115" x2="265" y2="115" stroke="var(--accent-primary, #1f6f78)" stroke-width="2.5"/>'
        '<polygon points="265,115 255,110 255,120" fill="var(--accent-primary, #1f6f78)"/>'
        f'<text x="204" y="104" fill="var(--accent-primary, #1f6f78)" font-size="12">F = {fuerza_n} N</text>'
        f"{friccion_svg}"
        "</svg>"
    )


def svg_talud_tablero() -> str:
    """Lámina curada SVG: perfil arquitectónico mesoamericano talud-tablero (Teotihuacan)."""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 340 200" role="img" '
        'aria-label="Perfil arquitectónico mesoamericano en talud y tablero">'
        "<title>Perfil arquitectónico talud-tablero</title>"
        '<line x1="20" y1="170" x2="320" y2="170" stroke="currentColor" stroke-width="1.5"/>'
        '<polygon points="40,170 70,125 270,125 300,170" fill="currentColor" fill-opacity="0.08" stroke="currentColor" stroke-width="2"/>'
        '<rect x="70" y="75" width="200" height="50" fill="var(--accent-primary, #1f6f78)" fill-opacity="0.12" stroke="currentColor" stroke-width="2"/>'
        '<rect x="84" y="87" width="172" height="26" fill="none" stroke="var(--accent-primary, #1f6f78)" stroke-width="1.8"/>'
        '<text x="140" y="104" fill="currentColor" font-size="11">Tablero</text>'
        '<text x="148" y="152" fill="currentColor" font-size="11">Talud</text>'
        "</svg>"
    )


def svg_perspectiva_renacentista() -> str:
    """Lámina curada SVG: perspectiva lineal cónica de un punto de fuga (Renacimiento)."""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 340 200" role="img" '
        'aria-label="Esquema de perspectiva lineal cónica con punto de fuga central">'
        "<title>Perspectiva lineal de un punto de fuga</title>"
        '<line x1="20" y1="95" x2="320" y2="95" stroke="currentColor" stroke-dasharray="5,4" stroke-width="1.4"/>'
        '<circle cx="170" cy="95" r="4.5" fill="var(--accent-primary, #1f6f78)"/>'
        '<g stroke="var(--accent-primary, #1f6f78)" stroke-width="1.6">'
        '<line x1="170" y1="95" x2="35" y2="180"/><line x1="170" y1="95" x2="305" y2="180"/>'
        '<line x1="170" y1="95" x2="35" y2="25"/><line x1="170" y1="95" x2="305" y2="25"/>'
        "</g>"
        '<rect x="115" y="65" width="110" height="60" fill="none" stroke="currentColor" stroke-width="2"/>'
        '<text x="180" y="88" fill="currentColor" font-size="11">Punto de fuga</text>'
        '<text x="26" y="88" fill="currentColor" font-size="10">Línea de horizonte</text>'
        "</svg>"
    )


def svg_abstraccion_geometrica() -> str:
    """Lámina curada SVG: composición neoplasticista de planos ortogonales."""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 200" role="img" '
        'aria-label="Composición de planos ortogonales y colores primarios">'
        "<title>Composición neoplasticista ortogonal</title>"
        '<rect x="30" y="20" width="240" height="160" fill="none" stroke="currentColor" stroke-width="3"/>'
        '<rect x="30" y="20" width="90" height="95" fill="var(--accent-primary, #1f6f78)" fill-opacity="0.28" stroke="currentColor" stroke-width="3"/>'
        '<rect x="195" y="115" width="75" height="65" fill="currentColor" fill-opacity="0.16" stroke="currentColor" stroke-width="3"/>'
        '<line x1="120" y1="20" x2="120" y2="180" stroke="currentColor" stroke-width="3"/>'
        '<line x1="30" y1="115" x2="270" y2="115" stroke="currentColor" stroke-width="3"/>'
        '<line x1="195" y1="20" x2="195" y2="180" stroke="currentColor" stroke-width="3"/>'
        "</svg>"
    )


def svg_solido_isometrico_escalonado(bloques_inferiores: int = 3, bloques_superiores: int = 1) -> str:
    """Lámina SVG 3D determinística para percepción espacial UAM CAD: sólido escalonado isométrico."""
    titulo = f"Sólido isométrico escalonado ({bloques_inferiores}+{bloques_superiores} cubos)"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 220" role="img" aria-label="{titulo}">'
        f"<title>{titulo}</title>"
        # Base escalonada en proyección isométrica
        '<polygon points="70,150 160,195 250,150 160,105" fill="currentColor" fill-opacity="0.06" stroke="currentColor" stroke-width="1.6"/>'
        '<polygon points="70,150 70,115 160,160 160,195" fill="var(--accent-primary, #1f6f78)" fill-opacity="0.18" stroke="currentColor" stroke-width="1.8"/>'
        '<polygon points="160,195 160,160 250,115 250,150" fill="currentColor" fill-opacity="0.14" stroke="currentColor" stroke-width="1.8"/>'
        '<polygon points="70,115 160,160 250,115 160,70" fill="currentColor" fill-opacity="0.05" stroke="currentColor" stroke-width="1.8"/>'
        # Escalón superior izquierdo
        '<polygon points="100,100 100,65 145,88 145,123" fill="var(--accent-primary, #1f6f78)" fill-opacity="0.28" stroke="currentColor" stroke-width="1.8"/>'
        '<polygon points="145,123 145,88 190,65 190,100" fill="currentColor" fill-opacity="0.20" stroke="currentColor" stroke-width="1.8"/>'
        '<polygon points="100,65 145,88 190,65 145,42" fill="currentColor" fill-opacity="0.08" stroke="currentColor" stroke-width="1.8"/>'
        '<text x="34" y="185" fill="currentColor" font-size="11">Frente →</text>'
        "</svg>"
    )


def svg_vistas_ortogonales_prisma() -> str:
    """Lámina SVG 3D para UAM CAD: relación entre alzado, planta y perfil."""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 340 200" role="img" '
        'aria-label="Vistas ortogonales: alzado, planta y perfil lateral">'
        "<title>Vistas ortogonales de prisma en L</title>"
        # Alzado (forma de L)
        '<polygon points="30,40 60,40 60,100 110,100 110,130 30,130" '
        'fill="var(--accent-primary, #1f6f78)" fill-opacity="0.18" stroke="currentColor" stroke-width="2"/>'
        '<text x="46" y="152" fill="currentColor" font-size="11">Alzado</text>'
        # Perfil lateral (rectángulo con línea horizontal)
        '<rect x="150" y="40" width="55" height="90" fill="currentColor" fill-opacity="0.08" stroke="currentColor" stroke-width="2"/>'
        '<line x1="150" y1="100" x2="205" y2="100" stroke="currentColor" stroke-width="1.8"/>'
        '<text x="162" y="152" fill="currentColor" font-size="11">Perfil</text>'
        # Planta (rectángulo con línea vertical)
        '<rect x="240" y="65" width="75" height="55" fill="currentColor" fill-opacity="0.08" stroke="currentColor" stroke-width="2"/>'
        '<line x1="270" y1="65" x2="270" y2="120" stroke="currentColor" stroke-width="1.8"/>'
        '<text x="260" y="152" fill="currentColor" font-size="11">Planta</text>'
        "</svg>"
    )
