import React, { useState } from 'react';
import { IonPage, IonContent, IonButton, IonInput, IonSpinner, IonAlert } from '@ionic/react';
import { useHistory } from 'react-router-dom';
import { login, getServer, setServer, esNativa } from '../api.js';

export function ServidorLink({ onCambio }) {
  const [abierto, setAbierto] = useState(false);
  const actual = getServer();
  return (
    <>
      <button type="button" onClick={() => setAbierto(true)} style={{ background: 'none', border: 0, color: '#5b6472', textDecoration: 'underline', fontSize: 13 }}>
        Servidor: {actual || 'sin configurar'}
      </button>
      <IonAlert isOpen={abierto} onDidDismiss={() => setAbierto(false)} header="Servidor de FireWatch"
        message="Dirección completa, por ejemplo https://mi-servidor.trycloudflare.com"
        inputs={[{ name: 'url', type: 'url', value: actual, placeholder: 'https://…' }]}
        buttons={[{ text: 'Cancelar', role: 'cancel' }, { text: 'Guardar', handler: (d) => { setServer(d.url); if (onCambio) onCambio(); } }]} />
    </>
  );
}

export default function Login() {
  const hist = useHistory();
  const [nombre, setNombre] = useState('');
  const [clave, setClave] = useState('');
  const [error, setError] = useState('');
  const [cargando, setCargando] = useState(false);
  const [, refrescar] = useState(0);

  const entrar = async (e) => {
    e.preventDefault();
    setError(''); setCargando(true);
    try { await login(nombre.trim(), clave); }
    catch (er) { setError(er.message); }
    finally { setCargando(false); }
  };

  return (
    <IonPage>
      <IonContent>
        <form className="centrado" onSubmit={entrar} style={{ paddingTop: 48 }}>
          <div className="marca" style={{ marginBottom: 6 }}><span className="llama"><i /></span>FireWatch</div>
          <p className="nota" style={{ marginTop: 0 }}>Reporta un incendio con una foto: un operador la revisa y, si es real, aparece en el mapa público.</p>
          <IonInput label="Nombre de usuario" labelPlacement="floating" fill="outline" value={nombre} autocomplete="username"
            onIonInput={(e) => setNombre(e.detail.value || '')} style={{ marginTop: 18 }} />
          <IonInput label="Contraseña" labelPlacement="floating" fill="outline" type="password" value={clave} autocomplete="current-password"
            onIonInput={(e) => setClave(e.detail.value || '')} style={{ marginTop: 12 }} />
          {error && <div className="error" role="alert">{error}</div>}
          <IonButton expand="block" type="submit" disabled={cargando || !nombre.trim() || !clave} style={{ marginTop: 16 }}>
            {cargando ? <IonSpinner name="dots" /> : 'Entrar'}
          </IonButton>
          <IonButton expand="block" fill="outline" onClick={() => hist.push('/registro')} style={{ marginTop: 8 }}>Crear cuenta</IonButton>
          <div style={{ textAlign: 'center', marginTop: 18 }}><ServidorLink onCambio={() => refrescar((n) => n + 1)} /></div>
          {esNativa() && !getServer() && <div className="aviso">Antes de entrar, ingresa la dirección del servidor de FireWatch (tócala arriba).</div>}
        </form>
      </IonContent>
    </IonPage>
  );
}
