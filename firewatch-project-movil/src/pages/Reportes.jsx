import React, { useState, useCallback } from 'react';
import { IonPage, IonContent, IonHeader, IonToolbar, IonTitle, IonRefresher, IonRefresherContent, IonList, IonItem, IonLabel, useIonViewWillEnter } from '@ionic/react';
import { misReportes } from '../api.js';

const TEXTO = { EN_REVISION: 'En revisión', CONFIRMADO: 'Confirmado por un operador', DESCARTADO: 'Descartado' };
const TIPO = { FIRE: 'Fuego', SMOKE: 'Humo' };

export default function Reportes() {
  const [items, setItems] = useState(null);
  const [error, setError] = useState('');
  const cargar = useCallback(async () => {
    try { setItems((await misReportes()).items); setError(''); } catch (e) { setError(e.message); }
  }, []);
  useIonViewWillEnter(() => { cargar(); });

  return (
    <IonPage>
      <IonHeader><IonToolbar><IonTitle>Mis reportes</IonTitle></IonToolbar></IonHeader>
      <IonContent>
        <IonRefresher slot="fixed" onIonRefresh={async (e) => { await cargar(); e.detail.complete(); }}><IonRefresherContent /></IonRefresher>
        <div className="centrado">
          {error && <div className="error" role="alert">{error}</div>}
          {items && items.length === 0 && <p className="nota">Todavía no has enviado reportes. Cuando envíes uno, aquí verás si un operador lo confirmó.</p>}
          <IonList lines="full" inset={false}>
            {(items || []).map((r) => (
              <IonItem key={r.id}>
                <IonLabel>
                  <h3>{TIPO[r.tipo] || r.tipo}</h3>
                  <p>{r.fecha_hora}</p>
                </IonLabel>
                <span className={`chip ${r.estado}`} slot="end">{TEXTO[r.estado] || r.estado}</span>
              </IonItem>
            ))}
          </IonList>
        </div>
      </IonContent>
    </IonPage>
  );
}
