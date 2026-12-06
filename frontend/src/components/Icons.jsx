/**
 * Jeu d'icônes SVG de l'application.
 * Un seul style (trait 1,7 px, angles arrondis) évite le mélange
 * emoji / glyphes texte qui donnait un rendu hétérogène.
 *
 * Chaque icône accepte `size` et hérite de la couleur du texte (currentColor).
 */

const strokeProps = {
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 1.7,
  strokeLinecap: "round",
  strokeLinejoin: "round",
  "aria-hidden": "true",
  focusable: "false",
};

function Icon({ size = 18, children, ...rest }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" {...strokeProps} {...rest}>
      {children}
    </svg>
  );
}

export function IconSnowflake(props) {
  return (
    <Icon {...props}>
      <path d="M12 3v18M4.2 7.2l15.6 9.6M19.8 7.2 4.2 16.8" />
    </Icon>
  );
}

export function IconDashboard(props) {
  return (
    <Icon {...props}>
      <rect x="3.4" y="3.4" width="7.2" height="7.2" rx="2" />
      <rect x="13.4" y="3.4" width="7.2" height="7.2" rx="2" />
      <rect x="3.4" y="13.4" width="7.2" height="7.2" rx="2" />
      <rect x="13.4" y="13.4" width="7.2" height="7.2" rx="2" />
    </Icon>
  );
}

export function IconLeaf(props) {
  return (
    <Icon {...props}>
      <path d="M20.4 3.6C10.9 3.6 4.2 9.2 4.2 17.4v3h2.9c8.2 0 13.3-6.7 13.3-16.8Z" />
      <path d="M4.2 20.4C7 14.9 11.4 11 16.6 8.8" />
    </Icon>
  );
}

export function IconBook(props) {
  return (
    <Icon {...props}>
      <path d="M12 6.6C10.4 5 8.4 4.4 4 4.4V19c4.4 0 6.4.6 8 2.2 1.6-1.6 3.6-2.2 8-2.2V4.4c-4.4 0-6.4.6-8 2.2Z" />
      <path d="M12 6.6v14.6" />
    </Icon>
  );
}

export function IconCart(props) {
  return (
    <Icon {...props}>
      <path d="M3 4h2.3l2.5 10.4h10L20.2 7H6.1" />
      <circle cx="9.6" cy="18.8" r="1.3" />
      <circle cx="17.4" cy="18.8" r="1.3" />
    </Icon>
  );
}

export function IconUser(props) {
  return (
    <Icon {...props}>
      <circle cx="12" cy="8" r="3.6" />
      <path d="M5 20.4a7 7 0 0 1 14 0" />
    </Icon>
  );
}

export function IconLogOut(props) {
  return (
    <Icon {...props}>
      <path d="M15.4 4H18a2.5 2.5 0 0 1 2.5 2.5v11A2.5 2.5 0 0 1 18 20h-2.6" />
      <path d="M10 8.4 6.4 12l3.6 3.6" />
      <path d="M6.4 12H15" />
    </Icon>
  );
}

export function IconBell(props) {
  return (
    <Icon {...props}>
      <path d="M18 9.6a6 6 0 1 0-12 0c0 4.6-1.8 6.1-1.8 6.1h15.6S18 14.2 18 9.6Z" />
      <path d="M10 19.4a2.2 2.2 0 0 0 4 0" />
    </Icon>
  );
}

export function IconPlus(props) {
  return (
    <Icon {...props}>
      <path d="M12 5v14M5 12h14" />
    </Icon>
  );
}

export function IconArrowRight(props) {
  return (
    <Icon {...props}>
      <path d="M4.6 12h14M13 6.4l5.6 5.6L13 17.6" />
    </Icon>
  );
}

export function IconCheck(props) {
  return (
    <Icon {...props}>
      <path d="M5 12.4 9.6 17 19 6.6" />
    </Icon>
  );
}

export function IconAlert(props) {
  return (
    <Icon {...props}>
      <circle cx="12" cy="12" r="8.8" />
      <path d="M12 7.8v5.1" />
      <path d="M12 16.3v.01" />
    </Icon>
  );
}

export function IconMail(props) {
  return (
    <Icon {...props}>
      <rect x="3" y="5.6" width="18" height="12.8" rx="2.6" />
      <path d="m4.6 7.8 7.4 5.2 7.4-5.2" />
    </Icon>
  );
}

export function IconLock(props) {
  return (
    <Icon {...props}>
      <rect x="4.6" y="10.4" width="14.8" height="9.6" rx="2.6" />
      <path d="M8.6 10.4V8a3.4 3.4 0 0 1 6.8 0v2.4" />
    </Icon>
  );
}

export function IconEye(props) {
  return (
    <Icon {...props}>
      <path d="M2.6 12S6 5.9 12 5.9 21.4 12 21.4 12 18 18.1 12 18.1 2.6 12 2.6 12Z" />
      <circle cx="12" cy="12" r="2.9" />
    </Icon>
  );
}

export function IconEyeOff(props) {
  return (
    <Icon {...props}>
      <path d="M4 4l16 16" />
      <path d="M9.9 6.2A9.5 9.5 0 0 1 12 5.9c6 0 9.4 6.1 9.4 6.1a17 17 0 0 1-2.8 3.6" />
      <path d="M6.5 8a17 17 0 0 0-3.9 4S6 18.1 12 18.1a9.7 9.7 0 0 0 3-.5" />
      <path d="M10.2 10.2a2.6 2.6 0 0 0 3.7 3.7" />
    </Icon>
  );
}

export function IconClock(props) {
  return (
    <Icon {...props}>
      <circle cx="12" cy="12" r="8.8" />
      <path d="M12 7.2V12l3.4 2" />
    </Icon>
  );
}

export function IconEuro(props) {
  return (
    <Icon {...props}>
      <path d="M17.5 6.6A6.2 6.2 0 0 0 7.6 9.4a6.2 6.2 0 0 0 0 5.2 6.2 6.2 0 0 0 9.9 2.8" />
      <path d="M4.8 10.6h7.4M4.8 13.4h7.4" />
    </Icon>
  );
}

export function IconNutrition(props) {
  return (
    <Icon {...props}>
      <path d="M12 21c4.2 0 7-2.9 7-7.2V4.4l-2.6 2.2L13.8 4 12 6.2 10.2 4 7.6 6.6 5 4.4v9.4C5 18.1 7.8 21 12 21Z" />
      <path d="M9 11.6c1.5-1 4.5-1 6 0" />
    </Icon>
  );
}
