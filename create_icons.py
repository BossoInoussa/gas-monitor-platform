#!/usr/bin/env python3
from PIL import Image, ImageDraw
import os

# Créer le dossier images
os.makedirs('static/images', exist_ok=True)

print("Création des icônes GasMonitor...")

for size in [192, 512]:
    # Image avec fond violet
    img = Image.new('RGB', (size, size), color='#667eea')
    draw = ImageDraw.Draw(img)
    
    # Cercle blanc au centre
    center = size // 2
    radius = int(size * 0.35)
    draw.ellipse(
        [center - radius, center - radius, center + radius, center + radius],
        fill='white'
    )
    
    # Lignes ondulées (symbole gaz)
    wind_color = '#667eea'
    line_width = max(3, size // 50)
    
    for i in range(3):
        y_offset = center - radius // 2 + (i * radius // 2)
        points = []
        for x in range(center - radius // 2, center + radius // 2, 10):
            y = y_offset + (10 if (x // 10) % 2 == 0 else -10)
            points.append((x, y))
        
        if len(points) > 1:
            draw.line(points, fill=wind_color, width=line_width, joint='curve')
    
    # Sauvegarder
    filename = f'static/images/icon-{size}.png'
    img.save(filename)
    print(f"Icône {size}x{size} créée : {filename}")

print("\nIcônes créées avec succès !")