// CUBO 3D SÓLIDO GIRANDO SOZINHO + CÂMERA INTERATIVA (W, A, S, D, Q, E)
// Resolução: 320x240 | VRAM: 0x2000 | Blitter: pintar_linha_vram

void main()
{
    int vram_base = 0x2000;
    int *teclado = 0x18000;

    // Ângulos em ponto fixo (escala 256 = 1.0)
    int cos_y = 256;
    int sin_y = 0;
    int cos_x = 256;
    int sin_x = 0;

    int cam_x = 0;
    int cam_y = 0;
    int cam_z = 250;

    int px0 = 0;
    int py0 = 0;
    int px1 = 0;
    int py1 = 0;
    int px2 = 0;
    int py2 = 0;
    int px3 = 0;
    int py3 = 0;
    int px4 = 0;
    int py4 = 0;
    int px5 = 0;
    int py5 = 0;
    int px6 = 0;
    int py6 = 0;
    int px7 = 0;
    int py7 = 0;

    int vx = 0;
    int vy = 0;
    int vz = 0;
    int rx = 0;
    int rz = 0;
    int ry2 = 0;
    int rz2 = 0;
    int z_rel = 0;

    int tx0 = 0;
    int ty0 = 0;
    int tx1 = 0;
    int ty1 = 0;
    int tx2 = 0;
    int ty2 = 0;
    int fcor = 0;

    while (1 == 1)
    {
        limpar_vram();

        // 1. Rotação automática contínua nos dois eixos (X e Y)
        int old_cy = cos_y;
        cos_y = cos_y - ((sin_y * 6) / 256);
        sin_y = sin_y + ((old_cy * 6) / 256);

        int old_cx = cos_x;
        cos_x = cos_x - ((sin_x * 4) / 256);
        sin_x = sin_x + ((old_cx * 4) / 256);

        // Auto-correção (Normalização) para o cubo nunca deformar após milhares de voltas!
        int mag_y = ((cos_y * cos_y) + (sin_y * sin_y)) / 256;
        if (mag_y > 0)
        {
            cos_y = (cos_y * 256) / mag_y;
            sin_y = (sin_y * 256) / mag_y;
        }
        int mag_x = ((cos_x * cos_x) + (sin_x * sin_x)) / 256;
        if (mag_x > 0)
        {
            cos_x = (cos_x * 256) / mag_x;
            sin_x = (sin_x * 256) / mag_x;
        }

        // 2. Controles suaves de câmera (W/S: Zoom | A/D: Lados | Q/E: Altura)
        int estado_teclas = *teclado;
        if (estado_teclas != 0)
        {
            if ((estado_teclas % 2) == 1)
            {
                cam_z = cam_z - 5;
                if (cam_z < 115)
                {
                    cam_z = 115;
                }
            }
            if (((estado_teclas / 2) % 2) == 1)
            {
                cam_z = cam_z + 5;
                if (cam_z > 650)
                {
                    cam_z = 650;
                }
            }
            if (((estado_teclas / 4) % 2) == 1)
            {
                cam_x = cam_x - 4;
            }
            if (((estado_teclas / 8) % 2) == 1)
            {
                cam_x = cam_x + 4;
            }
            if (((estado_teclas / 16) % 2) == 1)
            {
                cam_y = cam_y - 4;
            }
            if (((estado_teclas / 32) % 2) == 1)
            {
                cam_y = cam_y + 4;
            }
        }

        // 3. Projeta os 8 vértices do cubo
        int v = 0;
        while (v < 8)
        {
            if (v == 0)
            {
                vx = -55;
                vy = -55;
                vz = -55;
            }
            if (v == 1)
            {
                vx = 55;
                vy = -55;
                vz = -55;
            }
            if (v == 2)
            {
                vx = 55;
                vy = 55;
                vz = -55;
            }
            if (v == 3)
            {
                vx = -55;
                vy = 55;
                vz = -55;
            }
            if (v == 4)
            {
                vx = -55;
                vy = -55;
                vz = 55;
            }
            if (v == 5)
            {
                vx = 55;
                vy = -55;
                vz = 55;
            }
            if (v == 6)
            {
                vx = 55;
                vy = 55;
                vz = 55;
            }
            if (v == 7)
            {
                vx = -55;
                vy = 55;
                vz = 55;
            }

            rx = ((vx * cos_y) - (vz * sin_y)) / 256;
            rz = ((vx * sin_y) + (vz * cos_y)) / 256;

            ry2 = ((vy * cos_x) - (rz * sin_x)) / 256;
            rz2 = ((vy * sin_x) + (rz * cos_x)) / 256;

            z_rel = rz2 + cam_z;
            if (z_rel < 40)
            {
                z_rel = 40;
            }

            int sx = 160 + (((rx - cam_x) * 240) / z_rel);
            int sy = 120 + (((ry2 - cam_y) * 240) / z_rel);

            if (v == 0)
            {
                px0 = sx;
                py0 = sy;
            }
            if (v == 1)
            {
                px1 = sx;
                py1 = sy;
            }
            if (v == 2)
            {
                px2 = sx;
                py2 = sy;
            }
            if (v == 3)
            {
                px3 = sx;
                py3 = sy;
            }
            if (v == 4)
            {
                px4 = sx;
                py4 = sy;
            }
            if (v == 5)
            {
                px5 = sx;
                py5 = sy;
            }
            if (v == 6)
            {
                px6 = sx;
                py6 = sy;
            }
            if (v == 7)
            {
                px7 = sx;
                py7 = sy;
            }

            v = v + 1;
        }

        // 4. Rasteriza as 6 faces sólidas com iluminação dinâmica
        int face = 0;
        int ax = 0;
        int ay = 0;
        int bx = 0;
        int by = 0;
        int cx = 0;
        int cy = 0;
        int dx = 0;
        int dy = 0;
        int cor_base = 4;

        while (face < 6)
        {
            if (face == 0)
            {
                ax = px0;
                ay = py0;
                bx = px3;
                by = py3;
                cx = px2;
                cy = py2;
                dx = px1;
                dy = py1;
                cor_base = 4;
            }
            if (face == 1)
            {
                ax = px5;
                ay = py5;
                bx = px6;
                by = py6;
                cx = px7;
                cy = py7;
                dx = px4;
                dy = py4;
                cor_base = 6;
            }
            if (face == 2)
            {
                ax = px4;
                ay = py4;
                bx = px7;
                by = py7;
                cx = px3;
                cy = py3;
                dx = px0;
                dy = py0;
                cor_base = 3;
            }
            if (face == 3)
            {
                ax = px1;
                ay = py1;
                bx = px2;
                by = py2;
                cx = px6;
                cy = py6;
                dx = px5;
                dy = py5;
                cor_base = 5;
            }
            if (face == 4)
            {
                ax = px4;
                ay = py4;
                bx = px0;
                by = py0;
                cx = px1;
                cy = py1;
                dx = px5;
                dy = py5;
                cor_base = 2;
            }
            if (face == 5)
            {
                ax = px3;
                ay = py3;
                bx = px7;
                by = py7;
                cx = px6;
                cy = py6;
                dx = px2;
                dy = py2;
                cor_base = 7;
            }

            int cross = ((bx - ax) * (cy - ay)) - ((by - ay) * (cx - ax));

            if (cross < 0)
            {
                int luz = (0 - cross) / 70;
                if (luz < 20)
                {
                    luz = 20;
                }
                if (luz > 100)
                {
                    luz = 100;
                }
                fcor = cor_luz(cor_base, luz);

                int tri = 0;
                while (tri < 2)
                {
                    if (tri == 0)
                    {
                        tx0 = ax;
                        ty0 = ay;
                        tx1 = bx;
                        ty1 = by;
                        tx2 = cx;
                        ty2 = cy;
                    }
                    if (tri == 1)
                    {
                        tx0 = ax;
                        ty0 = ay;
                        tx1 = cx;
                        ty1 = cy;
                        tx2 = dx;
                        ty2 = dy;
                    }

                    int tmp = 0;
                    if (ty0 > ty1)
                    {
                        tmp = tx0;
                        tx0 = tx1;
                        tx1 = tmp;
                        tmp = ty0;
                        ty0 = ty1;
                        ty1 = tmp;
                    }
                    if (ty1 > ty2)
                    {
                        tmp = tx1;
                        tx1 = tx2;
                        tx2 = tmp;
                        tmp = ty1;
                        ty1 = ty2;
                        ty2 = tmp;
                    }
                    if (ty0 > ty1)
                    {
                        tmp = tx0;
                        tx0 = tx1;
                        tx1 = tmp;
                        tmp = ty0;
                        ty0 = ty1;
                        ty1 = tmp;
                    }

                    int total_h = ty2 - ty0;
                    if (total_h > 0)
                    {
                        int y = ty0;
                        while (y <= ty2)
                        {
                            if (y >= 0)
                            {
                                if (y < 240)
                                {
                                    int x_lado1 = tx0 + (((tx2 - tx0) * (y - ty0)) / total_h);
                                    int x_lado2 = tx0;

                                    if (y < ty1)
                                    {
                                        int seg_h = ty1 - ty0;
                                        if (seg_h > 0)
                                        {
                                            x_lado2 = tx0 + (((tx1 - tx0) * (y - ty0)) / seg_h);
                                        }
                                    }
                                    else
                                    {
                                        int seg_h2 = ty2 - ty1;
                                        if (seg_h2 > 0)
                                        {
                                            x_lado2 = tx1 + (((tx2 - tx1) * (y - ty1)) / seg_h2);
                                        }
                                        else
                                        {
                                            x_lado2 = tx1;
                                        }
                                    }

                                    int x_ini = x_lado1;
                                    int x_fim = x_lado2;
                                    if (x_ini > x_fim)
                                    {
                                        tmp = x_ini;
                                        x_ini = x_fim;
                                        x_fim = tmp;
                                    }

                                    if (x_ini < 0)
                                    {
                                        x_ini = 0;
                                    }
                                    if (x_fim > 319)
                                    {
                                        x_fim = 319;
                                    }

                                    int end_linha = vram_base + (y * 320) + x_ini;
                                    int largura_linha = (x_fim - x_ini) + 1;
                                    pintar_linha_vram(end_linha, largura_linha, fcor);
                                }
                            }
                            y = y + 1;
                        }
                    }
                    tri = tri + 1;
                }
            }

            face = face + 1;
        }

        vsync();
    }
}
