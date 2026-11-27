import React, { useEffect, useState } from 'react';
import { IonApp, IonRouterOutlet, IonTabs, IonTabBar, IonTabButton, IonLabel, setupIonicReact } from '@ionic/react';
import { IonReactHashRouter } from '@ionic/react-router';
import { Route, Redirect } from 'react-router-dom';
import { sesion, suscribir } from './api.js';
import Login from './pages/Login.jsx';
import Registro from './pages/Registro.jsx';
import Camara from './pages/Camara.jsx';
import Reportes from './pages/Reportes.jsx';
import Cuenta from './pages/Cuenta.jsx';

setupIonicReact({ mode: 'md' });

export default function App() {
  const [s, setS] = useState(sesion());
  useEffect(() => suscribir(setS), []);
  const dentro = Boolean(s.token);

  return (
    <IonApp>
      <IonReactHashRouter key={dentro ? 'dentro' : 'fuera'}>
        {dentro ? (
          <IonTabs>
            <IonRouterOutlet>
              <Route path="/camara" component={Camara} exact />
              <Route path="/reportes" component={Reportes} exact />
              <Route path="/cuenta" component={Cuenta} exact />
              <Redirect to="/camara" />
            </IonRouterOutlet>
            <IonTabBar slot="bottom">
              <IonTabButton tab="camara" href="/camara"><IonLabel>Reportar</IonLabel></IonTabButton>
              <IonTabButton tab="reportes" href="/reportes"><IonLabel>Mis reportes</IonLabel></IonTabButton>
              <IonTabButton tab="cuenta" href="/cuenta"><IonLabel>Cuenta</IonLabel></IonTabButton>
            </IonTabBar>
          </IonTabs>
        ) : (
          <IonRouterOutlet>
            <Route path="/login" component={Login} exact />
            <Route path="/registro" component={Registro} exact />
            <Redirect to="/login" />
          </IonRouterOutlet>
        )}
      </IonReactHashRouter>
    </IonApp>
  );
}
