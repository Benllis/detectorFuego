import React, { useRef, useState, useEffect, useCallback } from 'react';
import { IonPage, IonContent, IonHeader, IonToolbar, IonTitle, IonSegment, IonSegmentButton, IonLabel, IonButton, IonSpinner, useIonViewDidEnter, useIonViewWillLeave } from '@ionic/react';
import { Geolocation } from '@capacitor/geolocation';
import CamaraVista from '../components/CamaraVista.jsx';
import { enviarReporte } from '../api.js';

export default function Camara() {
  const [activa, setActiva] = useState(true);
  const [tipo, setTipo] = useState('FIRE');
  const [estadoCam, setEstadoCam] = useState('iniciando');
  const [gps, setGps] = useState(null);                // { lat, lon, prec }
  const [gpsError, setGpsError] = useState('');
  const [foto, setFoto] = useState(null);              // { blob, src }
  const [enviando, setEnviando] = useState(false);
  const [resultado, setResultado] = useState(null);    // { ok, texto }
  const camara = useRef(null);

  useIonViewDidEnter(() => setActiva(true));
  useIonViewWillLeave(() => setActiva(false));

  const ubicar = useCallback(async () => {
    setGps(null); setGpsError('');
    try {
      const p = await Geolocation.getCurrentPosition({ enableHighAccuracy: true, timeout: 20000, maximumAge: 15000 });
      setGps({ lat: p.coords.latitude, lon: p.coords.longitude, prec: Math.round(p.coords.accuracy || 0) });
    } catch { setGpsError('No pude obtener tu ubicación. Activa el GPS y da el permiso de ubicación.'); }
  }, []);
  useEffect(() => { ubicar(); }, [ubicar]);
  useEffect(() => () => { if (foto) URL.revokeObjectURL(foto.src); }, [foto]);

  const alEstado = (e, archivo) => {
    if (e === 'archivo') setFoto({ blob: archivo, src: URL.createObjectURL(archivo) });
    else setEstadoCam(e);
  };
  const tomar = async () => {
    try { const b = await camara.current.capturar(); setFoto({ blob: b, src: URL.createObjectURL(b) }); setResultado(null); }
    catch (e) { setResultado({ ok: false, texto: e.message }); }
  };
  const enviar = async () => {
    if (!gps) return;
    setEnviando(true); setResultado(null);
    try {
      await enviarReporte(tipo, [gps.lat, gps.lon], foto.blob);
      setFoto(null);
      setResultado({ ok: true, texto: 'Enviado. Un operador de FireWatch revisará tu foto; mira el estado en "Mis reportes".' });
    } catch (e) { setResultado({ ok: false, texto: e.message }); }
    finally { setEnviando(false); }
  };

  return (
    <IonPage>
      <IonHeader><IonToolbar><IonTitle>Reportar un incendio</IonTitle></IonToolbar></IonHeader>
      <IonContent>
        <div className="centrado">
          <IonSegment value={tipo} onIonChange={(e) => setTipo(e.detail.value)} aria-label="Qué ves">
            <IonSegmentButton value="FIRE"><IonLabel>Veo fuego</IonLabel></IonSegmentButton>
            <IonSegmentButton value="SMOKE"><IonLabel>Veo humo</IonLabel></IonSegmentButton>
          </IonSegment>

          <div style={{ marginTop: 12 }}>
            {foto ? (
              <div className="camara"><img src={foto.src} alt="Foto lista para enviar" /></div>
            ) : activa ? (
              <CamaraVista ref={camara} onEstado={alEstado} maximo={1280} calidad={0.8} />
            ) : <div className="camara" />}
          </div>

          <p className="nota" role="status" style={{ margin: '10px 0 0' }}>
            {gps ? `Ubicación lista (precisión ±${gps.prec} m)` : gpsError ? gpsError : 'Buscando tu ubicación…'}
            {gpsError && <> <button type="button" onClick={ubicar} style={{ background: 'none', border: 0, color: '#c2380a', textDecoration: 'underline' }}>Reintentar</button></>}
          </p>

          {resultado && <div className={resultado.ok ? 'ok' : 'error'} role="alert">{resultado.texto}</div>}

          {foto ? (
            <div style={{ display: 'flex', gap: 8, marginTop: 12 }}>
              <IonButton expand="block" fill="outline" style={{ flex: 1 }} disabled={enviando} onClick={() => { setFoto(null); setResultado(null); }}>Repetir</IonButton>
              <IonButton expand="block" style={{ flex: 2 }} disabled={enviando || !gps} onClick={enviar}>
                {enviando ? <IonSpinner name="dots" /> : 'Enviar a FireWatch'}
              </IonButton>
            </div>
          ) : (
            <div className="disparo"><button type="button" aria-label="Sacar foto" disabled={estadoCam !== 'lista'} onClick={tomar} /></div>
          )}

          <div className="aviso">Si hay peligro inmediato llama al <b>132</b> (Bomberos) o al <b>130</b> (CONAF). Esta app no reemplaza a los organismos de emergencia, y enviar reportes falsos puede cancelar tu cuenta.</div>
        </div>
      </IonContent>
    </IonPage>
  );
}
