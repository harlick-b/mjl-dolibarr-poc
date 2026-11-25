import { createRoot } from 'react-dom/client'
import { App, makeRouter } from '@/App/router'
import { PwaUpdate } from '@/App/PwaUpdate'
import '@/assets/tailwind.css'

const router = makeRouter()
createRoot(document.getElementById('root')).render(
  <>
    <App router={router} />
    <PwaUpdate />
  </>,
)
