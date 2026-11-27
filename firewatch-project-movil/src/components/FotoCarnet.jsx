import React, { useRef, useState } from 'react';
import { IonButton, IonModal, IonHeader, IonToolbar, IonTitle, IonButtons, IonContent } from '@ionic/react';
import CamaraVista from './CamaraVista.jsx';

/** Botón + miniatura para una de las dos fotos del carnet. `onFoto(blob)` recibe el JPEG. */
export default function FotoCarnet({ etiqueta, ayuda, blob, onFoto }) {
  const [abierto, setAbierto] = useState(false);
  const [estado, setEstado] = useState('iniciando');
  const camara = useRef(null);
  const url = useRef(null);
  if (blob && (!url.current || url.current.blob !== blob)) { url.current = { blob, src: URL.createObjectURL(blob) }; }
  if (!blob) url.current = null;

  const cerrar = () => setAbierto(false);
  const disparar = async () => {
    try { onFoto(await camara.current.capturar()); cerrar(); } catch { /* el botón se vuelve a habilitar */ }
  };
  const alEstado = (e, archivo) => { if (e === 'archivo') { onFoto(archivo); cerrar(); } else setEstado(e); };

  return (
    <div className="fila-foto">
      {url.current ? <img src={url.current.src} alt={`Foto del ${etiqueta}`} /> : <div style={{ width: 84, height: 56, borderRadius: 8, background: '#e9e5db' }} aria-hidden="true" />}
      <div style={{ flex: 1 }}>
        <div style={{ fontWeight: 600 }}>{etiqueta}</div>
        <div className="nota">{blob ? 'Lista' : ayuda}</div>
      </div>
      <IonButton size="default" fill={blob ? 'outline' : 'solid'} onClick={() => { setEstado('iniciando'); setAbierto(true); }}>
        {blob ? 'Repetir' : 'Fotografiar'}
      </IonButton>
      <IonModal isOpen={abierto} onDidDismiss={cerrar}>
        <IonHeader><IonToolbar><IonTitle>{etiqueta}</IonTitle>
          <IonButtons slot="end"><IonButton onClick={cerrar}>Cancelar</IonButton></IonButtons></IonToolbar></IonHeader>
        <IonContent className="ion-padding">
          {abierto && <CamaraVista ref={camara} guia maximo={2200} calidad={0.9} onEstado={alEstado} />}
          <p className="nota">Encuadra el carnet completo dentro del marco, con buena luz y sin reflejos. La foto solo sirve para leer tu RUT y no se guarda.</p>
          <div className="disparo"><button type="button" aria-label="Tomar foto" disabled={estado !== 'lista'} onClick={disparar} /></div>
          {/* La cámara del teléfono saca la foto en alta resolución y con enfoque automático: lo mejor para leer el texto chico del dorso. */}
          <IonButton expand="block" fill="outline" style={{ marginTop: 12 }} onClick={() => camara.current && camara.current.elegirArchivo()}>
            Usar la cámara del teléfono (más nítida)
          </IonButton>
        </IonContent>
      </IonModal>
    </div>
  );
}
