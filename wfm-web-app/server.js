const express = require('express');
const path = require('path');
const cors = require('cors');
const fs = require('fs').promises;

const app = express();
const PORT = process.env.PORT || 3002;

// Mapeo de tipos a nombres de archivo
const fileMap = {
    'asignacion': 'asignacion_normalizada.json',
    'retencion': 'retencion_normalizada.json',
    'servicios_atom': 'servicios_atom_normalizada.json'
};

// Ruta base para los datos
const dataPath = 'C:\\Users\\Promass\\Documents\\HILARIO\\proyecto_etl\\data\\processed';

// Middleware
app.use(cors());
app.use(express.json());

// Static assets
app.use(express.static(path.join(__dirname, 'public')));
app.use('/src', express.static(path.join(__dirname, 'src')));

// API Routes
app.get('/api/datos/:tipo', async (req, res) => {
    try {
        const tipo = req.params.tipo;
        
        console.log('=== INICIO DE SOLICITUD ===');
        console.log('Tipo solicitado:', tipo);
        
        // Verificar si el tipo es válido
        if (!fileMap[tipo]) {
            return res.status(400).json({ 
                error: 'Tipo de dato no válido',
                tiposDisponibles: Object.keys(fileMap)
            });
        }

        const fileName = fileMap[tipo];
        const filePath = path.join(dataPath, fileName);
        
        console.log('Ruta del archivo:', filePath);
        
        try {
            // Verificar si el archivo existe
            await fs.access(filePath);
            
            // Leer y enviar el archivo
            const data = await fs.readFile(filePath, 'utf8');
            res.json(JSON.parse(data));
            
        } catch (error) {
            console.error('Error al leer el archivo:', error);
            res.status(404).json({ 
                error: 'No se encontró el archivo de datos',
                archivoBuscado: fileName,
                rutaBuscada: dataPath
            });
        }
        
    } catch (error) {
        console.error('Error en el servidor:', error);
        res.status(500).json({ 
            error: 'Error interno del servidor',
            mensaje: error.message
        });
    }
});

// Legacy mounts
app.use('/legacy/web', express.static(path.join(__dirname, '..', 'WEB')));
app.use('/legacy/intranet', express.static(path.join(__dirname, '..', 'intranet_wfm')));

// Fallback to index.html for SPA routing
app.get('*', (req, res) => {
    res.sendFile(path.join(__dirname, 'public', 'index.html'));
});

// Iniciar servidor
app.listen(PORT, () => {
    console.log(`Servidor WFM ejecutándose en http://localhost:${PORT}`);
    console.log(`API disponible en http://localhost:${PORT}/api/datos/:tipo`);
});
