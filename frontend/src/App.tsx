import React from 'react';
import Dashboard from './pages/Dashboard';

const FASTAPI_DOCS_URL = 'http://127.0.0.1:8000/docs';

function App() {
  React.useEffect(() => {
    if (typeof window === 'undefined') return;
    if (new URLSearchParams(window.location.search).get('page') === 'api-docs') {
      window.location.replace(FASTAPI_DOCS_URL);
    }
  }, []);

  const openFastApiDocs = React.useCallback(() => {
    if (typeof window === 'undefined') return;
    window.location.assign(FASTAPI_DOCS_URL);
  }, []);

  return (
    <div className="App">
      <Dashboard onOpenApiDocs={openFastApiDocs} />
    </div>
  );
}

export default App;
