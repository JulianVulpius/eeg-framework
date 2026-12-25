import '@fontsource-variable/inter'
import './assets/styles/main.css'

import { createApp } from 'vue'

import App from './App.vue'
import router from './router'

import i18n, { chosenLanguage, loadLocaleMessages } from './i18n';
import { defaultLanguage, languageOfBrowser } from './config/languageConfig';
import { initTheme } from './composables/useTheme';
import api, { setAuthHandlers } from './services/api';
import { useAuth } from './composables/useAuth';
import { useGlobalModal } from './composables/useGlobalModal';
import { watchLabels } from './utils/a11yLabels';
import { createReporter } from './utils/errorReport';

initTheme();

const app = createApp(App);

const auth = useAuth();
setAuthHandlers({
  onUnauthenticated: () => {
    auth.forget();
    const current = router.currentRoute.value;
    if (current.name !== 'login') router.push({ name: 'login', query: { next: current.fullPath, expired: '1' } });
  },
  onSecondFactor: () => auth.refresh().then(() => router.push({ name: 'two-factor' })),
  onInvitationEnded: () => auth.refresh().then(() => router.push({ name: 'join' })),
  onPasswordChange: () => auth.refresh().then(() => router.push({ name: 'change-password' })),
  onKiosk: async () => {
    await auth.refresh();
    if (router.currentRoute.value.path === '/sessions/runner') {
      const { showWarning } = useGlobalModal();
      showWarning(i18n.global.t('kiosk.blocked'), i18n.global.t('common.warning'));
    } else {
      router.push('/');
    }
  }
});

const reportClientError = createReporter((report) =>
  api.post('client-errors/', report, { hideToast: true, silentErrors: true }));
const tellUnexpectedError = (error, source, info) => {
  if (reportClientError(error, source, info, window.location.pathname)) {
    useGlobalModal().showWarning(i18n.global.t('errors.unexpected'), i18n.global.t('common.error'));
  }
};
app.config.errorHandler = (error, _instance, info) => {
  console.error(error);
  tellUnexpectedError(error, 'vue', info);
};
window.addEventListener('unhandledrejection', (event) => tellUnexpectedError(event.reason, 'promise'));
window.addEventListener('error', (event) => tellUnexpectedError(event.error || event.message, 'window'));

app.use(router);
app.use(i18n);

const chosen = chosenLanguage();
const initialLocale = chosen || languageOfBrowser(navigator.languages?.length ? navigator.languages : [navigator.language]) || defaultLanguage;

const mount = () => {
  app.mount('#app');
  watchLabels();
};

loadLocaleMessages(initialLocale, !!chosen).then(mount).catch(error => {
  console.error("Kritischer Fehler beim Laden der Initialsprache:", error);
  mount();
});
