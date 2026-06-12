"""
Pipeline de ML para procesamiento de WSI

Este módulo contiene la lógica principal del pipeline:
1. Lectura de WSI (multi-nivel)
2. Detección de foreground
3. Tiling selectivo
4. Extracción de features (DenseNet121)
5. Clasificación (CDF)
6. Explicabilidad
7. Generación de reportes
"""

import time
import logging
from pathlib import Path
import numpy as np
import torch
from PIL import Image
import json

# Configuración básica de logging para asegurar salida en consola
logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(message)s')
logger = logging.getLogger(__name__)


class WSIPipeline:
    """
    Pipeline completo de procesamiento de WSI
    """
    
    def __init__(self, wsi_path, output_dir, config):
        self.wsi_path = Path(wsi_path)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.config = config
        
        # Crear subdirectorios
        self.tiles_dir = self.output_dir / 'tiles'
        self.tiles_dir.mkdir(exist_ok=True)
        
        self.device = torch.device(config.get('device', 'cpu'))
        
        logger.info(f"Pipeline inicializado para {wsi_path}")
        logger.info(f"Device: {self.device}")
    
    def run(self, progress_callback=None):
        start_time = time.time()

        def update_progress(pct, msg):
            logger.info(f"[PIPELINE] Progreso: {pct}% - {msg}")
            if progress_callback:
                progress_callback(pct, msg)

        try:
            logger.info("[PIPELINE] Iniciando procesamiento de WSI...")

            update_progress(5, "Cargando WSI...")
            wsi_info = self._load_wsi()
            logger.info(f"[PIPELINE] WSI info: {wsi_info}")

            update_progress(15, "Detectando región de interés...")
            roi_mask = self._detect_foreground(wsi_info)
            logger.info(f"[PIPELINE] ROI mask shape: {roi_mask.shape if hasattr(roi_mask, 'shape') else type(roi_mask)}")

            update_progress(25, "Generando tiles...")
            tiles = self._generate_tiles(wsi_info, roi_mask)
            logger.info(f"[PIPELINE] Número de tiles generados: {len(tiles)}")

            update_progress(40, "Cargando modelo de ML...")
            model = self._load_model()
            logger.info(f"[PIPELINE] Modelo cargado: {type(model)}")

            update_progress(50, f"Extrayendo features de {len(tiles)} tiles...")
            features, tile_coords = self._extract_features(tiles, model)
            logger.info(f"[PIPELINE] Features shape: {np.shape(features)}")

            update_progress(75, "Clasificando...")
            prediction = self._classify(features, model)
            logger.info(f"[PIPELINE] Predicción: {prediction}")

            update_progress(85, "Generando explicabilidad...")
            explainability = self._generate_explainability(features, tile_coords, tiles, prediction)
            logger.info("[PIPELINE] Explicabilidad generada")

            update_progress(95, "Generando heatmap...")
            heatmap_path = self._generate_heatmap(wsi_info, explainability)
            logger.info(f"[PIPELINE] Heatmap generado: {heatmap_path}")

            processing_time = time.time() - start_time
            update_progress(100, "Pipeline completado")

            # PDF opcional (solo si existe el método)
            pdf_path = None
            if hasattr(self, "_generate_pdf"):
                try:
                    pdf_path = self._generate_pdf(prediction, explainability)
                except Exception as e:
                    logger.warning(f"[PIPELINE] No se pudo generar PDF: {e}")

            results = {
                "predicted_class": prediction["class"],
                "confidence_score": float(prediction["confidence"]),
                "class_probabilities": prediction["probabilities"],
                "top_tiles_metadata": explainability["top_tiles"],
                "heatmap_path": str(heatmap_path),
                "pdf_path": str(pdf_path) if pdf_path else None,
                "processing_time": float(processing_time),
                "metadata": {
                    "num_tiles": int(len(tiles)),
                    "wsi_dimensions": list(wsi_info["dimensions"]),
                    "device": str(self.device),
                    "wsi_path": str(wsi_info.get("path")),
                },
            }

            # Guardar resultados UNA sola vez
            out_json = self.output_dir / "results.json"
            with open(out_json, "w", encoding="utf-8") as f:
                json.dump(results, f, indent=2, ensure_ascii=False, default=str)

            logger.info(f"[PIPELINE] Resultados guardados en {out_json}")
            return results

        except Exception as e:
            logger.error(f"Error en pipeline: {str(e)}", exc_info=True)
            raise
    
    def _load_wsi(self):
        """
        Cargar WSI usando openslide o tifffile
        TODO: Implementar lectura real de TIFF/WSI
        """
        # Placeholder - implementar con openslide-python o tifffile
        return {
            "path": str(self.wsi_path),   # ✅
            "dimensions": (50000, 40000),
            "level_count": 4,
        }
    
    def _detect_foreground(self, wsi_info):
        """
        Detectar regiones con tejido (no fondo)
        TODO: Implementar detección real con thresholding
        """
        # Placeholder - implementar detección de tejido
        return np.ones((100, 100), dtype=bool)
    
    def _generate_tiles(self, wsi_info, roi_mask):
        """
        Generar tiles de tamaño fijo del WSI
        TODO: Implementar tiling real
        """
        # Placeholder - generar tiles dummy
        tile_size = self.config['tile_size']
        num_tiles = 100  # ejemplo
        
        tiles = []
        for i in range(num_tiles):
            # Crear tile dummy
            tile = np.random.randint(0, 255, (tile_size, tile_size, 3), dtype=np.uint8)
            tiles.append({
                'image': tile,
                'coords': (i * tile_size, 0),
                'index': i
            })
        
        return tiles
    
    def _load_model(self):
        """
        Cargar modelo DenseNet121 + CDF
        TODO: Implementar carga real del modelo
        """
        # Placeholder - modelo dummy
        from torchvision import models
        model = models.densenet121(pretrained=False)
        model.eval()
        model.to(self.device)
        return model
    
    def _extract_features(self, tiles, model):
        """
        Extraer features usando DenseNet121
        TODO: Implementar extracción real
        """
        features = []
        coords = []
        
        for tile_data in tiles:
            # Placeholder - features aleatorias
            feat = np.random.randn(1024)
            features.append(feat)
            coords.append(tile_data['coords'])
        
        return np.array(features), coords
    
    def _classify(self, features, model):
        """
        Clasificación usando CDF
        TODO: Implementar clasificación real
        """
        # Placeholder - predicción dummy
        classes = ['NORMAL', 'ASC-US', 'LSIL', 'ASC-H', 'HSIL', 'CANCER']
        probabilities = np.random.dirichlet(np.ones(len(classes)))
        
        predicted_idx = np.argmax(probabilities)
        
        return {
            'class': classes[predicted_idx],
            'confidence': float(probabilities[predicted_idx]),
            'probabilities': {cls: float(prob) for cls, prob in zip(classes, probabilities)}
        }
    
    def _generate_explainability(self, features, tile_coords, tiles, prediction):
        """
        Generar top-k tiles más relevantes
        TODO: Implementar selección real basada en atención/gradientes
        """
        top_k = self.config.get('top_k_tiles', 50)
        
        # Placeholder - seleccionar tiles aleatorios
        indices = np.random.choice(len(tiles), min(top_k, len(tiles)), replace=False)
        
        top_tiles = []
        for idx in indices:
            tile_path = self.tiles_dir / f'top_tile_{idx}.png'
            Image.fromarray(tiles[idx]['image']).save(tile_path)
            
            top_tiles.append({
                'index': int(idx),
                'coords': tile_coords[idx],
                'relevance_score': float(np.random.rand()),
                'path': str(tile_path)
            })
        
        return {'top_tiles': top_tiles}
    
    def _generate_heatmap(self, wsi_info, explainability):
        """
        Generar heatmap de atención
        TODO: Implementar heatmap real
        """
        heatmap = np.random.rand(200, 200) * 255
        heatmap_path = self.output_dir / "heatmap.png"
        Image.fromarray(heatmap.astype(np.uint8)).save(heatmap_path)
        return str(heatmap_path)

    def _generate_pdf(self, prediction, explainability):
        """
        Genera un PDF simple con resultados del pipeline.
        Devuelve: ruta (str) del PDF generado.
        """
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
        from reportlab.lib.units import inch

        pdf_path = self.output_dir / "report.pdf"
        c = canvas.Canvas(str(pdf_path), pagesize=letter)
        width, height = letter

        y = height - 1 * inch

        # Título
        c.setFont("Helvetica-Bold", 16)
        c.drawString(1 * inch, y, "CERVI-SCAN - Reporte de Inferencia")
        y -= 0.35 * inch

        # Info general
        c.setFont("Helvetica", 11)
        c.drawString(1 * inch, y, f"WSI: {str(self.wsi_path)}")
        y -= 0.25 * inch

        c.drawString(1 * inch, y, f"Predicción: {prediction.get('class')}  |  Confianza: {prediction.get('confidence'):.4f}")
        y -= 0.35 * inch

        # Probabilidades
        c.setFont("Helvetica-Bold", 12)
        c.drawString(1 * inch, y, "Probabilidades por clase:")
        y -= 0.25 * inch

        c.setFont("Helvetica", 10)
        probs = prediction.get("probabilities", {})
        for cls, prob in probs.items():
            c.drawString(1.1 * inch, y, f"- {cls}: {prob:.4f}")
            y -= 0.18 * inch
            if y < 1 * inch:
                c.showPage()
                y = height - 1 * inch
                c.setFont("Helvetica", 10)

        # Heatmap (si existe)
        heatmap_file = self.output_dir / "heatmap.png"
        if heatmap_file.exists():
            if y < 3.5 * inch:
                c.showPage()
                y = height - 1 * inch

            c.setFont("Helvetica-Bold", 12)
            c.drawString(1 * inch, y, "Heatmap:")
            y -= 0.25 * inch

            # Insertar imagen
            img_w = 5.5 * inch
            img_h = 3.0 * inch
            c.drawImage(str(heatmap_file), 1 * inch, y - img_h, width=img_w, height=img_h, preserveAspectRatio=True, mask='auto')
            y -= (img_h + 0.35 * inch)

        # Top tiles (si existen)
        top_tiles = explainability.get("top_tiles", []) if explainability else []
        if top_tiles:
            c.setFont("Helvetica-Bold", 12)
            c.drawString(1 * inch, y, "Top tiles (muestras):")
            y -= 0.25 * inch

            # Muestra hasta 6 tiles
            show_tiles = top_tiles[:6]
            tile_size = 2.2 * inch
            x0 = 1 * inch
            x = x0
            row_h = tile_size + 0.35 * inch

            for i, t in enumerate(show_tiles):
                tile_path = t.get("path")
                if tile_path and Path(tile_path).exists():
                    if y < 1.8 * inch:
                        c.showPage()
                        y = height - 1 * inch
                        c.setFont("Helvetica-Bold", 12)
                        c.drawString(1 * inch, y, "Top tiles (continuación):")
                        y -= 0.25 * inch
                        x = x0

                    c.drawImage(str(tile_path), x, y - tile_size, width=tile_size, height=tile_size, preserveAspectRatio=True, mask='auto')
                    c.setFont("Helvetica", 9)
                    c.drawString(x, y - tile_size - 0.15 * inch, f"idx={t.get('index')} score={t.get('relevance_score', 0):.3f}")
                    x += tile_size + 0.3 * inch

                    # 2 por fila
                    if (i + 1) % 2 == 0:
                        x = x0
                        y -= row_h

        c.save()
        return str(pdf_path)
