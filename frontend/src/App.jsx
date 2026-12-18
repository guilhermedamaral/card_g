import { Routes, Route } from 'react-router-dom'
import Home from './pages/Home.jsx'
import Loja from './pages/Loja.jsx'
import Album from './pages/Album.jsx'

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/loja" element={<Loja />} />
      <Route path="/album" element={<Album />} />
    </Routes>
  )
}
