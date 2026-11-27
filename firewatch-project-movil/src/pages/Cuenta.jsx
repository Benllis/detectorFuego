import React, { useEffect, useState } from 'react';
import { IonPage, IonContent, IonHeader, IonToolbar, IonTitle, IonButton, IonItem, IonLabel, IonList } from '@ionic/react';
import { yo, cerrarSesion, getServer } from '../api.js';
import { ServidorLink } from './Login.jsx';

export default function Cuenta() {
  const [d, setD] = useState(null);
  const [error, setError] = useState('');
  useEffect(() => { yo().then(setD).catch((e) => setError(e.message)); }, []);
  return (
    <IonPage>
      <IonHeader><IonToolbar><IonTitle>Mi cuenta</IonTitle></IonToolbar></IonHeader>
      <IonContent>
        <div className="centrado">
          {error && <div className="error" role="alert">{error}</div>}
          {d && (
            <IonList inset={false}>
              <IonItem><IonLabel><p>Usuario</p><h3>{d.username}</h3></IonLabel></IonItem>
              <IonItem><IonLabel><p>Correo</p><h3>{d.correo}</h3></IonLabel></IonItem>
              <IonItem><IonLabel><p>RUT</p><h3>{d.rut}</h3></IonLabel></IonItem>
            </IonList>
          )}
          <p className="nota">Tu carnet se verificó al registrarte y las fotos no se guardaron: solo queda tu RUT con la mayor parte oculta.</p>
          <IonButton expand="block" fill="outline" onClick={cerrarSesion} style={{ marginTop: 12 }}>Cerrar sesión</IonButton>
          <div style={{ textAlign: 'center', marginTop: 18 }}><ServidorLink /></div>
        </div>
      </IonContent>
    </IonPage>
  );
}
