/**
 * IBME 2.0 — Parametric Multi-Archetype 3D BIM Bridge Generator (Three.js)
 * Membangun 7 model BIM 3D berbeda sesuai kategori & tipe struktur jembatan di Koridor Tol Alpha:
 *   1. overpass    : Overpass Jalan Tol — PC-I Girder Prategang + Jalan Tol Bawah + Pagar Anti-Lempar
 *   2. interchange : Interchange / Simpang Susun — Box Girder Prategang 4 Bentang + Pilar Hammerhead/V-Pier
 *   3. jpo         : JPO — Rangka Baja Warren Truss + Kanopi Lengkung + Tangga Akses Pejalan Kaki
 *   4. sungai      : Jembatan Bentang Sungai — 3 Bentang Lebar + Pilar Cutwater + Aliran Sungai & Rip-Rap
 *   5. local_road  : Jembatan Jalan Lokal — T-Beam Beton Bertulang + Sandaran Pipa Baja
 *   6. box_culvert : Box Culvert / Underpass — Twin-Cell Box Beton + Headwall/Wing Wall + Tol di Atas
 *   7. flyover     : Flyover Rel Kereta — PC-U Girder Komposit 4 Bentang + Double Track Rel & Catenary LAA
 *
 * Seluruh elemen struktural terpetakan ke 12 WBS ID resmi (WBS-1-1-1 s.d. WBS-3-1-1) sehingga
 * interaksi klik, hover, BIM Kondisi, Heatmap, Wireframe, X-Ray, Isolasi, dan TLS Point Cloud
 * bekerja penuh pada seluruh 7 tipe model BIM.
 */

export const ARCHETYPE_META = {
  overpass: {
    key: 'overpass',
    label: 'Overpass · PC-I Girder',
    shortLabel: 'Overpass PC-I',
    structureDesc: 'Beton Prategang PC-I Girder (2 Bentang) + Jalan Tol Aktif & Pagar Anti-Lempar',
    sampleId: 'BUJT-A01',
    accent: '#2563eb',
  },
  interchange: {
    key: 'interchange',
    label: 'Interchange · Box Girder',
    shortLabel: 'Box Girder',
    structureDesc: 'Viaduct Box Girder Prategang Trapesium (4 Bentang) + Pilar Hammerhead & PJU Median',
    sampleId: 'BUJT-A13',
    accent: '#7c3aed',
  },
  jpo: {
    key: 'jpo',
    label: 'JPO · Rangka Baja Truss',
    shortLabel: 'JPO Truss',
    structureDesc: 'Rangka Baja Warren Truss + Kanopi Semi-Transparan + Tangga Akses Pejalan Kaki',
    sampleId: 'BUJT-A05',
    accent: '#0891b2',
  },
  sungai: {
    key: 'sungai',
    label: 'Sungai · Pilar Cutwater',
    shortLabel: 'Sungai/Kanal',
    structureDesc: 'Beton Prategang Bentang Sungai (3 Bentang Lebar) + Pilar Pemecah Arus & Rip-Rap Scour',
    sampleId: 'BUJT-A10',
    accent: '#0f766e',
  },
  local_road: {
    key: 'local_road',
    label: 'Jalan Lokal · T-Beam',
    shortLabel: 'Local T-Beam',
    structureDesc: 'Beton Bertulang T-Beam Kompak (2 Bentang) + Abutment Lebar & Sandaran Pipa Baja',
    sampleId: 'BUJT-A02',
    accent: '#d97706',
  },
  box_culvert: {
    key: 'box_culvert',
    label: 'Box Culvert · Twin-Cell',
    shortLabel: 'Box Culvert',
    structureDesc: 'Box Culvert Beton Bertulang Ganda (Twin-Cell) + Headwall, Wing Wall & Tol di Atas',
    sampleId: 'BUJT-A35',
    accent: '#475569',
  },
  flyover: {
    key: 'flyover',
    label: 'Flyover · PC-U Girder & Rel',
    shortLabel: 'Flyover Rel',
    structureDesc: 'Flyover PC-U Girder Komposit (4 Bentang Tinggi) + Double-Track Rel KA & Portal LAA',
    sampleId: 'BUJT-A33',
    accent: '#dc2626',
  },
};

export function detectArchetype(bridge) {
  if (!bridge) return 'overpass';
  const kat = (bridge.kategori_aset || '').toLowerCase();
  const tipe = (bridge.tipe || '').toLowerCase();
  const nama = (bridge.nama || '').toLowerCase();

  if (kat.includes('jpo') || nama.includes('jpo') || tipe.includes('rangka baja')) return 'jpo';
  if (kat.includes('box culvert') || tipe.includes('box culvert') || nama.includes('box culvert') || nama.includes('underpass')) return 'box_culvert';
  if (kat.includes('railway') || kat.includes('flyover') || tipe.includes('pc-u') || nama.includes('flyover') || nama.includes('rel')) return 'flyover';
  if (kat.includes('interchange') || tipe.includes('box girder') || nama.includes('interchange')) return 'interchange';
  if (kat.includes('sungai') || kat.includes('kanal') || nama.includes('sungai') || nama.includes('kanal')) return 'sungai';
  if (kat.includes('local') || tipe.includes('t-beam') || nama.includes('jalan lokal')) return 'local_road';
  return 'overpass';
}

function clamp(v, lo, hi) {
  return Math.max(lo, Math.min(hi, v));
}

/**
 * Helper pembuat komponen lingkungan (tidak terikat WBS, masuk bridgeRoot agar ter-dispose bersih saat ganti jembatan).
 */
function addEnvTollRoad(THREE, addEnv, { axis = 'z', width = 26, length = 150, y = 0.02 } = {}) {
  const matAsph = new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.92 });
  const matMark = new THREE.MeshStandardMaterial({ color: 0xf8fafc, roughness: 0.7 });
  const matYel  = new THREE.MeshStandardMaterial({ color: 0xfacc15, roughness: 0.7 });
  const matMed  = new THREE.MeshStandardMaterial({ color: 0xcbd5e1, roughness: 0.85 });

  if (axis === 'z') {
    // Jalan tol melintang di sumbu Z (tegak lurus jembatan sumbu X)
    addEnv(new THREE.BoxGeometry(width, 0.08, length), matAsph, [0, y, 0]);
    // Concrete median barrier
    addEnv(new THREE.BoxGeometry(0.9, 0.9, length), matMed, [0, y + 0.45, 0]);
    // Garis bahu kuning
    [-1.2, 1.2].forEach(x => addEnv(new THREE.BoxGeometry(0.16, 0.09, length), matYel, [x, y + 0.01, 0]));
    // Marka lajur putus-putus
    [-width * 0.25, width * 0.25, -width * 0.42, width * 0.42].forEach(x => {
      for (let z = -length / 2 + 6; z < length / 2 - 4; z += 10) {
        addEnv(new THREE.BoxGeometry(0.14, 0.09, 4.2), matMark, [x, y + 0.01, z]);
      }
    });
    // Mobil ilustrasi di jalan tol bawah
    const carCols = [0xeab308, 0x38bdf8, 0xef4444, 0xf8fafc, 0x64748b];
    [[-6.5, -24, 0], [-9.5, 18, 1], [6.5, -14, 2], [9.5, 28, 3], [-6.5, 42, 4]].forEach(([cx, cz, ci]) => {
      addEnv(new THREE.BoxGeometry(1.9, 0.9, 4.1), new THREE.MeshStandardMaterial({ color: carCols[ci], roughness: 0.4, metalness: 0.3 }), [cx, y + 0.55, cz]);
      addEnv(new THREE.BoxGeometry(1.6, 0.55, 2.0), new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.25 }), [cx, y + 1.15, cz]);
    });
  } else {
    // Jalan tol di sumbu X (sejajar jembatan)
    addEnv(new THREE.BoxGeometry(length, 0.08, width), matAsph, [0, y, 0]);
    addEnv(new THREE.BoxGeometry(length, 0.9, 0.9), matMed, [0, y + 0.45, 0]);
  }
}

function addEnvRailway(THREE, addEnv, { length = 150, y = 0.02 } = {}) {
  const ballastMat = new THREE.MeshStandardMaterial({ color: 0x78716c, roughness: 0.96 });
  const sleeperMat = new THREE.MeshStandardMaterial({ color: 0x57534e, roughness: 0.9 });
  const railMat    = new THREE.MeshStandardMaterial({ color: 0x94a3b8, roughness: 0.35, metalness: 0.8 });
  const mastMat    = new THREE.MeshStandardMaterial({ color: 0x475569, roughness: 0.45, metalness: 0.65 });
  const wireMat    = new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.5 });

  // Gravel ballast bed (double track along Z)
  addEnv(new THREE.BoxGeometry(16, 0.24, length), ballastMat, [0, y + 0.1, 0]);
  [-3.2, 3.2].forEach(tx => {
    // Concrete sleepers
    for (let z = -length / 2 + 2; z < length / 2; z += 1.6) {
      addEnv(new THREE.BoxGeometry(2.5, 0.14, 0.24), sleeperMat, [tx, y + 0.26, z]);
    }
    // Dual steel rails
    [-0.72, 0.72].forEach(rx => {
      addEnv(new THREE.BoxGeometry(0.1, 0.18, length), railMat, [tx + rx, y + 0.38, 0]);
    });
  });
  // Catenary LAA portal masts
  [-48, -24, 24, 48].forEach(z => {
    [-7.2, 7.2].forEach(x => addEnv(new THREE.BoxGeometry(0.32, 7.5, 0.32), mastMat, [x, y + 3.75, z]));
    addEnv(new THREE.BoxGeometry(15.2, 0.25, 0.25), mastMat, [0, y + 7.2, z]);
  });
  [-3.2, 3.2].forEach(tx => addEnv(new THREE.BoxGeometry(0.06, 0.06, length), wireMat, [tx, y + 6.4, 0]));
}

function addGroundBase(THREE, addEnv, { size = 240, grass = false } = {}) {
  const gnd = new THREE.Mesh(
    new THREE.PlaneGeometry(size, size * 0.75),
    new THREE.MeshStandardMaterial({ color: grass ? 0xcbd9c6 : 0xd4dde0, roughness: 0.95 })
  );
  gnd.rotation.x = -Math.PI / 2;
  gnd.position.y = -0.02;
  gnd.receiveShadow = true;
  addEnv(gnd);

  const grid = new THREE.GridHelper(size, 48, 0xa8bac4, 0xc4d0d6);
  grid.position.y = 0.01;
  addEnv(grid);
}

/**
 * Bangun model BIM 3D sesuai archetype jembatan dan kembalikan parameter kamera + lintasan drone.
 */
export function buildParametricBridge(THREE, bridge, ctx) {
  const { addWbsMesh, addEnvObj, makeMat, DEFAULT_COLORS } = ctx;
  const archetype = detectArchetype(bridge);
  const meta = ARCHETYPE_META[archetype];

  const rawL = parseFloat(bridge?.panjang) || 65;
  const rawW = parseFloat(bridge?.lebar) || 14;
  // Skala proporsional enak dipandang di 3D viewport
  const L = clamp(rawL, 26, 128);
  const W = clamp(rawW, 3.4, 24);

  const box = (w, h, d) => new THREE.BoxGeometry(w, h, d);
  const cyl = (rTop, rBot, h, s = 12) => new THREE.CylinderGeometry(rTop, rBot, h, s);

  const addEnv = (geoOrMesh, mat, pos, rot) => {
    if (geoOrMesh.isObject3D) {
      addEnvObj(geoOrMesh);
      return geoOrMesh;
    }
    const m = new THREE.Mesh(geoOrMesh, mat);
    if (pos) m.position.set(...pos);
    if (rot) m.rotation.set(...rot);
    m.castShadow = true;
    m.receiveShadow = true;
    addEnvObj(m);
    return m;
  };

  let camPos = [L * 0.85, 32, L * 0.78];
  let camTarget = [0, 6, 0];
  let droneBounds = { rangeX: L * 0.54, radiusZ: W * 0.5 + 4.8, centerY: 8.5, radiusY: 7.0 };
  let spanCount = 2;

  // ============================================================================
  // 1. OVERPASS JALAN TOL — PC-I Girder Prategang (2 Bentang + Tol Bawah + Pagar Anti-Lempar)
  // ============================================================================
  if (archetype === 'overpass') {
    const oL = clamp(rawL, 52, 82);
    const oW = clamp(rawW, 11, 16.5);
    const halfL = oL / 2;
    spanCount = 2;
    const Y = { pileB: -4.5, pcT: 1.3, pierT: 7.4, bearT: 7.75, girdT: 9.35, slabT: 9.65, asphT: 9.75, trotT: 9.95 };

    addGroundBase(THREE, addEnv, { grass: true });
    addEnvTollRoad(THREE, addEnv, { axis: 'z', width: Math.min(oL * 0.68, 34), length: 160 });

    // Oprit / embankment miring di belakang abutment
    const rampMat = new THREE.MeshStandardMaterial({ color: 0x64748b, roughness: 0.92 });
    const slopeMat = new THREE.MeshStandardMaterial({ color: 0x86a37c, roughness: 0.95 });
    [-1, 1].forEach(side => {
      const rx = side * (halfL + 11);
      addEnv(box(20, 4.8, oW + 3), slopeMat, [rx, 2.4, 0]);
      addEnv(box(20, 0.35, oW - 0.8), rampMat, [rx, Y.asphT - 2.2, 0], [0, 0, -side * 0.21]);
    });

    // WBS-1-1-1 Fondasi Tiang
    [-halfL, 0, halfL].forEach(px => {
      [-oW * 0.32, 0, oW * 0.32].forEach(pz => {
        addWbsMesh(cyl(0.42, 0.46, 4.5), makeMat(DEFAULT_COLORS['WBS-1-1-1'], 0.9), [px, -2.25, pz], 'WBS-1-1-1');
      });
    });
    // WBS-1-1-2 Pilecap
    [[-halfL, 3.6, oW + 0.6], [0, 2.6, oW * 0.85], [halfL, 3.6, oW + 0.6]].forEach(([px, pw, pd]) => {
      addWbsMesh(box(pw, Y.pcT, pd), makeMat(DEFAULT_COLORS['WBS-1-1-2'], 0.85), [px, Y.pcT / 2, 0], 'WBS-1-1-2');
    });
    // WBS-1-2-1 Pilar Portal Ganda di Median + Abutment
    const pierH = Y.pierT - Y.pcT;
    [-oW * 0.26, oW * 0.26].forEach(pz => {
      addWbsMesh(cyl(0.75, 0.85, pierH, 16), makeMat(DEFAULT_COLORS['WBS-1-2-1'], 0.72), [0, Y.pcT + pierH / 2, pz], 'WBS-1-2-1');
    });
    addWbsMesh(box(2.2, 1.1, oW * 0.92), makeMat(0xcfd8dc, 0.7), [0, Y.pierT - 0.55, 0], 'WBS-1-2-1');
    [-halfL, halfL].forEach(px => {
      addWbsMesh(box(2.1, pierH, oW + 0.4), makeMat(DEFAULT_COLORS['WBS-1-2-1'], 0.78), [px, Y.pcT + pierH / 2, 0], 'WBS-1-2-1');
    });
    // WBS-1-3-2 Wing Wall
    [-1, 1].forEach(side => {
      [-oW / 2 - 0.3, oW / 2 + 0.3].forEach(pz => {
        addWbsMesh(box(7.5, 4.8, 0.55), makeMat(DEFAULT_COLORS['WBS-1-3-2'], 0.8), [side * (halfL + 4.4), Y.pcT + 2.4, pz], 'WBS-1-3-2');
      });
    });

    // 5 Gelagar PC-I Prategang (WBS-2-1-1) + Bearing (WBS-2-4-1)
    const nGird = 5;
    const gSpacing = (oW - 2.2) / (nGird - 1);
    const girdH = Y.girdT - Y.bearT;
    for (let i = 0; i < nGird; i++) {
      const gz = -(oW - 2.2) / 2 + i * gSpacing;
      // Bearing pada 3 sumbu tumpuan
      [-halfL, 0, halfL].forEach(px => {
        addWbsMesh(box(0.75, 0.35, 0.75), makeMat(DEFAULT_COLORS['WBS-2-4-1'], 0.4, 0.2), [px, Y.pierT + 0.175, gz], 'WBS-2-4-1');
      });
      // Web PC-I + Top/Bottom Flange
      addWbsMesh(box(oL, girdH * 0.78, 0.32), makeMat(DEFAULT_COLORS['WBS-2-1-1'], 0.65), [0, Y.bearT + girdH / 2, gz], 'WBS-2-1-1');
      addWbsMesh(box(oL, 0.22, 0.85), makeMat(DEFAULT_COLORS['WBS-2-1-1'], 0.65), [0, Y.bearT + 0.11, gz], 'WBS-2-1-1');
      addWbsMesh(box(oL, 0.22, 0.95), makeMat(DEFAULT_COLORS['WBS-2-1-1'], 0.65), [0, Y.girdT - 0.11, gz], 'WBS-2-1-1');
    }
    // WBS-2-1-2 Diafragma
    for (let x = -halfL + 6; x <= halfL - 6; x += 8) {
      addWbsMesh(box(0.32, girdH * 0.78, oW - 1.8), makeMat(DEFAULT_COLORS['WBS-2-1-2'], 0.72), [x, Y.bearT + girdH / 2, 0], 'WBS-2-1-2');
    }
    // WBS-2-2-1 Lantai, WBS-2-2-2 Aspal, WBS-2-2-3 Trotoar & Kerb, WBS-2-3-1 Siar Muai
    addWbsMesh(box(oL, 0.32, oW), makeMat(DEFAULT_COLORS['WBS-2-2-1'], 0.85), [0, Y.girdT + 0.16, 0], 'WBS-2-2-1');
    addWbsMesh(box(oL - 0.6, 0.1, oW - 2.4), makeMat(DEFAULT_COLORS['WBS-2-2-2'], 0.96), [0, Y.slabT + 0.05, 0], 'WBS-2-2-2');
    [-oW / 2 + 0.65, oW / 2 - 0.65].forEach(pz => {
      addWbsMesh(box(oL, 0.28, 1.15), makeMat(DEFAULT_COLORS['WBS-2-2-3'], 0.88), [0, Y.slabT + 0.14, pz], 'WBS-2-2-3');
    });
    [-halfL, 0, halfL].forEach(px => {
      addWbsMesh(box(0.28, 0.18, oW), makeMat(DEFAULT_COLORS['WBS-2-3-1'], 0.4), [px, Y.slabT + 0.1, 0], 'WBS-2-3-1');
    });
    // WBS-3-1-1 Parapet Beton + Pagar Kawat Anti-Lempar (khas Overpass Tol!)
    [-oW / 2 + 0.2, oW / 2 - 0.2].forEach(pz => {
      addWbsMesh(box(oL, 0.9, 0.34), makeMat(0xb0bec5, 0.8), [0, Y.trotT + 0.45, pz], 'WBS-3-1-1');
      // Tiang pagar kawat anti-lempar di atas parapet
      for (let x = -halfL; x <= halfL; x += 3) {
        addWbsMesh(box(0.08, 1.85, 0.08), makeMat(DEFAULT_COLORS['WBS-3-1-1'], 0.4, 0.55), [x, Y.trotT + 1.82, pz], 'WBS-3-1-1');
      }
      addWbsMesh(box(oL, 1.6, 0.04), new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.5, metalness: 0.6, transparent: true, opacity: 0.38 }), [0, Y.trotT + 1.75, pz], 'WBS-3-1-1');
      addWbsMesh(box(oL, 0.08, 0.08), makeMat(DEFAULT_COLORS['WBS-3-1-1'], 0.4, 0.6), [0, Y.trotT + 2.7, pz], 'WBS-3-1-1');
    });
    camPos = [oL * 0.78, 28, oL * 0.72];
    droneBounds = { rangeX: halfL + 4, radiusZ: oW / 2 + 4.5, centerY: 9.2, radiusY: 7.2 };
  }

  // ============================================================================
  // 2. INTERCHANGE / SIMPANG SUSUN — Box Girder Prategang 4 Bentang + Pilar Hammerhead
  // ============================================================================
  else if (archetype === 'interchange') {
    const iL = clamp(rawL * 0.78, 96, 126);
    const iW = clamp(rawW, 16, 21);
    const halfL = iL / 2;
    spanCount = 4;
    const spanL = iL / 4;
    const pierXs = [-halfL, -spanL, 0, spanL, halfL];
    const Y = { pcT: 1.5, pierT: 10.5, bearT: 10.95, boxT: 13.35, slabT: 13.75, asphT: 13.86 };

    addGroundBase(THREE, addEnv, { size: 280, grass: true });
    addEnvTollRoad(THREE, addEnv, { axis: 'z', width: 28, length: 180 });

    // WBS-1-1-1 Fondasi & WBS-1-1-2 Pilecap
    pierXs.forEach(px => {
      [-iW * 0.28, 0, iW * 0.28].forEach(pz => {
        addWbsMesh(cyl(0.55, 0.62, 5.2), makeMat(DEFAULT_COLORS['WBS-1-1-1'], 0.9), [px, -2.6, pz], 'WBS-1-1-1');
      });
      addWbsMesh(box(4.2, Y.pcT, iW * 0.78), makeMat(DEFAULT_COLORS['WBS-1-1-2'], 0.85), [px, Y.pcT / 2, 0], 'WBS-1-1-2');
    });

    // WBS-1-2-1 Pilar Hammerhead / V-Pier Tinggi (3 tengah) + Abutment (2 ujung)
    const pH = Y.pierT - Y.pcT;
    [-spanL, 0, spanL].forEach(px => {
      // Kolom oktagonal/masif tengah
      addWbsMesh(box(2.8, pH - 1.5, 4.6), makeMat(DEFAULT_COLORS['WBS-1-2-1'], 0.72), [px, Y.pcT + (pH - 1.5) / 2, 0], 'WBS-1-2-1');
      // Hammerhead cap melebar
      addWbsMesh(box(3.6, 1.5, iW * 0.72), makeMat(0xcfd8dc, 0.7), [px, Y.pierT - 0.75, 0], 'WBS-1-2-1');
    });
    [-halfL, halfL].forEach(px => {
      addWbsMesh(box(2.6, pH, iW), makeMat(DEFAULT_COLORS['WBS-1-2-1'], 0.78), [px, Y.pcT + pH / 2, 0], 'WBS-1-2-1');
    });
    // WBS-1-3-2 Wing Wall
    [-1, 1].forEach(side => {
      [-iW / 2 - 0.3, iW / 2 + 0.3].forEach(pz => {
        addWbsMesh(box(9, 6.5, 0.6), makeMat(DEFAULT_COLORS['WBS-1-3-2'], 0.8), [side * (halfL + 5.2), Y.pcT + 3.25, pz], 'WBS-1-3-2');
      });
    });

    // WBS-2-4-1 Pot/Elastomer Bearing Ganda
    pierXs.forEach(px => {
      [-iW * 0.24, iW * 0.24].forEach(pz => {
        addWbsMesh(cyl(0.65, 0.7, 0.45, 16), makeMat(DEFAULT_COLORS['WBS-2-4-1'], 0.35, 0.4), [px, Y.pierT + 0.225, pz], 'WBS-2-4-1');
      });
    });

    // WBS-2-1-1 Twin Box Girder Beton Prategang (Trapezoidal/Cantilevered profile)
    const boxH = Y.boxT - Y.bearT;
    [-iW * 0.23, iW * 0.23].forEach(bz => {
      // Bottom cell box
      addWbsMesh(box(iL, boxH * 0.55, iW * 0.32), makeMat(DEFAULT_COLORS['WBS-2-1-1'], 0.6), [0, Y.bearT + boxH * 0.275, bz], 'WBS-2-1-1');
      // Upper wider trapezoidal shoulder
      addWbsMesh(box(iL, boxH * 0.45, iW * 0.43), makeMat(0x90a4ae, 0.62), [0, Y.bearT + boxH * 0.775, bz], 'WBS-2-1-1');
    });
    // WBS-2-1-2 Diafragma Internal / Penyalur Beban Tumpuan
    pierXs.forEach(px => {
      addWbsMesh(box(1.1, boxH * 0.9, iW * 0.85), makeMat(DEFAULT_COLORS['WBS-2-1-2'], 0.7), [px, Y.bearT + boxH / 2, 0], 'WBS-2-1-2');
    });
    // WBS-2-2-1 Deck Cantilever, WBS-2-2-2 Aspal 2 Arah, WBS-2-2-3 Median & Kerb, WBS-2-3-1 Siar Muai Modular
    addWbsMesh(box(iL, 0.4, iW), makeMat(DEFAULT_COLORS['WBS-2-2-1'], 0.84), [0, Y.boxT + 0.2, 0], 'WBS-2-2-1');
    [-iW * 0.24, iW * 0.24].forEach(az => {
      addWbsMesh(box(iL - 0.8, 0.12, iW * 0.41), makeMat(DEFAULT_COLORS['WBS-2-2-2'], 0.96), [0, Y.slabT + 0.06, az], 'WBS-2-2-2');
    });
    // Median Concrete Barrier (WBS-2-2-3)
    addWbsMesh(box(iL, 0.95, 0.85), makeMat(DEFAULT_COLORS['WBS-2-2-3'], 0.86), [0, Y.slabT + 0.475, 0], 'WBS-2-2-3');
    pierXs.forEach(px => {
      addWbsMesh(box(0.4, 0.22, iW), makeMat(DEFAULT_COLORS['WBS-2-3-1'], 0.4), [px, Y.slabT + 0.11, 0], 'WBS-2-3-1');
    });
    // WBS-3-1-1 Parapet New Jersey + Lampu PJU Ganda Median
    [-iW / 2 + 0.28, iW / 2 - 0.28].forEach(pz => {
      addWbsMesh(box(iL, 1.05, 0.48), makeMat(DEFAULT_COLORS['WBS-3-1-1'], 0.75), [0, Y.slabT + 0.525, pz], 'WBS-3-1-1');
    });
    for (let x = -halfL + 12; x <= halfL - 12; x += 22) {
      addWbsMesh(cyl(0.11, 0.16, 6.2, 10), makeMat(0x94a3b8, 0.35, 0.75), [x, Y.slabT + 3.8, 0], 'WBS-3-1-1');
      addWbsMesh(box(0.14, 0.14, 3.6), makeMat(0x94a3b8, 0.35, 0.75), [x, Y.slabT + 6.8, 0], 'WBS-3-1-1');
    }
    camPos = [iL * 0.68, 38, iL * 0.62];
    camTarget = [0, 9, 0];
    droneBounds = { rangeX: halfL + 4, radiusZ: iW / 2 + 5.5, centerY: 13.2, radiusY: 8.5 };
  }

  // ============================================================================
  // 3. JPO — Rangka Baja Warren Truss + Kanopi Lengkung + Tangga Akses
  // ============================================================================
  else if (archetype === 'jpo') {
    const jL = clamp(rawL, 46, 68);
    const jW = clamp(rawW, 3.4, 5.2);
    const halfL = jL / 2;
    spanCount = 2;
    const Y = { pcT: 1.0, pierT: 6.2, bearT: 6.45, deckT: 6.85, trussT: 9.85 };

    addGroundBase(THREE, addEnv, { grass: true });
    addEnvTollRoad(THREE, addEnv, { axis: 'z', width: Math.min(jL * 0.72, 34), length: 150 });

    // WBS-1-1-1 Fondasi & WBS-1-1-2 Pilecap
    [-halfL, 0, halfL].forEach(px => {
      [-jW * 0.4, jW * 0.4].forEach(pz => {
        addWbsMesh(cyl(0.32, 0.36, 4.0), makeMat(DEFAULT_COLORS['WBS-1-1-1'], 0.9), [px, -2.0, pz], 'WBS-1-1-1');
      });
      addWbsMesh(box(2.2, Y.pcT, jW + 1.4), makeMat(DEFAULT_COLORS['WBS-1-1-2'], 0.85), [px, Y.pcT / 2, 0], 'WBS-1-1-2');
    });

    // WBS-1-2-1 Kolom Portal Baja/Beton Ramping (Ujung & Median)
    const colH = Y.pierT - Y.pcT;
    [-halfL, 0, halfL].forEach(px => {
      [-jW / 2 - 0.15, jW / 2 + 0.15].forEach(pz => {
        addWbsMesh(cyl(0.32, 0.36, colH, 14), makeMat(DEFAULT_COLORS['WBS-1-2-1'], 0.5, 0.4), [px, Y.pcT + colH / 2, pz], 'WBS-1-2-1');
      });
      addWbsMesh(box(0.85, 0.65, jW + 0.9), makeMat(DEFAULT_COLORS['WBS-1-2-1'], 0.5, 0.4), [px, Y.pierT - 0.32, 0], 'WBS-1-2-1');
    });

    // WBS-1-3-2 Dinding / Ramp & Tangga Akses Pejalan Kaki di Kedua Ujung
    [-1, 1].forEach(side => {
      const sx = side * (halfL + 6.8);
      // Tangga miring turun ke permukaan
      const stairMesh = addWbsMesh(box(12.5, 0.45, jW * 0.82), makeMat(DEFAULT_COLORS['WBS-1-3-2'], 0.75), [sx, Y.deckT / 2, jW * 0.55], 'WBS-1-3-2');
      stairMesh.rotation.z = -side * 0.48;
      // Landing platform ujung
      addWbsMesh(box(3.4, 0.4, jW * 1.45), makeMat(DEFAULT_COLORS['WBS-1-3-2'], 0.78), [side * (halfL + 1.6), Y.deckT - 0.2, jW * 0.25], 'WBS-1-3-2');
      // Kolom penumpu tangga
      addWbsMesh(cyl(0.24, 0.28, Y.deckT * 0.55), makeMat(DEFAULT_COLORS['WBS-1-2-1'], 0.6), [sx, Y.deckT * 0.27, jW * 0.55], 'WBS-1-2-1');
    });

    // WBS-2-4-1 Bearing Baja/Elastomer
    [-halfL, 0, halfL].forEach(px => {
      [-jW / 2 + 0.2, jW / 2 - 0.2].forEach(pz => {
        addWbsMesh(box(0.5, 0.25, 0.5), makeMat(DEFAULT_COLORS['WBS-2-4-1'], 0.4, 0.3), [px, Y.pierT + 0.125, pz], 'WBS-2-4-1');
      });
    });

    // WBS-2-1-1 RANGKA BAJA WARREN TRUSS (Bottom Chord, Top Chord, Diagonal Members!)
    const nPanels = 14;
    const panelL = jL / nPanels;
    const trussH = Y.trussT - Y.deckT;
    const trussMat = makeMat(0x0284c7, 0.38, 0.65);
    [-jW / 2, jW / 2].forEach(pz => {
      // Bottom & Top Chord
      addWbsMesh(box(jL, 0.26, 0.26), trussMat, [0, Y.deckT - 0.1, pz], 'WBS-2-1-1');
      addWbsMesh(box(jL, 0.24, 0.24), trussMat, [0, Y.trussT, pz], 'WBS-2-1-1');
      // Vertical posts & Diagonal Warren Bracing
      for (let i = 0; i <= nPanels; i++) {
        const x0 = -halfL + i * panelL;
        addWbsMesh(box(0.18, trussH, 0.18), trussMat, [x0, Y.deckT + trussH / 2, pz], 'WBS-2-1-1');
        if (i < nPanels) {
          const xc = x0 + panelL / 2;
          const diagLen = Math.hypot(panelL, trussH);
          const angle = Math.atan2(trussH, panelL) * (i % 2 === 0 ? 1 : -1);
          const dm = addWbsMesh(box(diagLen, 0.16, 0.16), trussMat, [xc, Y.deckT + trussH / 2, pz], 'WBS-2-1-1');
          dm.rotation.z = angle;
        }
      }
    });

    // WBS-2-1-2 Gelagar Melintang Bawah & Ikatan Angin Atas (Top Portal Bracing)
    for (let i = 0; i <= nPanels; i++) {
      const x0 = -halfL + i * panelL;
      addWbsMesh(box(0.22, 0.26, jW), makeMat(DEFAULT_COLORS['WBS-2-1-2'], 0.5, 0.5), [x0, Y.deckT - 0.25, 0], 'WBS-2-1-2');
      addWbsMesh(box(0.18, 0.18, jW), makeMat(DEFAULT_COLORS['WBS-2-1-2'], 0.5, 0.5), [x0, Y.trussT, 0], 'WBS-2-1-2');
    }

    // WBS-2-2-1 Lantai Komposit, WBS-2-2-2 Lapis Anti-Slip, WBS-2-2-3 Kerb/Tepi, WBS-2-3-1 Siar Muai
    addWbsMesh(box(jL, 0.24, jW), makeMat(DEFAULT_COLORS['WBS-2-2-1'], 0.8), [0, Y.deckT - 0.05, 0], 'WBS-2-2-1');
    addWbsMesh(box(jL - 0.4, 0.08, jW - 0.5), makeMat(0x475569, 0.92), [0, Y.deckT + 0.1, 0], 'WBS-2-2-2');
    [-jW / 2 + 0.18, jW / 2 - 0.18].forEach(pz => {
      addWbsMesh(box(jL, 0.18, 0.26), makeMat(DEFAULT_COLORS['WBS-2-2-3'], 0.85), [0, Y.deckT + 0.14, pz], 'WBS-2-2-3');
    });
    [-halfL, 0, halfL].forEach(px => {
      addWbsMesh(box(0.2, 0.14, jW), makeMat(DEFAULT_COLORS['WBS-2-3-1'], 0.4), [px, Y.deckT + 0.12, 0], 'WBS-2-3-1');
    });

    // WBS-3-1-1 Railing Pengaman + Kanopi Atap Lengkung Semi-Transparan
    [-jW / 2 + 0.08, jW / 2 - 0.08].forEach(pz => {
      addWbsMesh(box(jL, 1.15, 0.05), new THREE.MeshStandardMaterial({ color: 0x38bdf8, roughness: 0.4, metalness: 0.4, transparent: true, opacity: 0.35 }), [0, Y.deckT + 0.72, pz], 'WBS-3-1-1');
    });
    addWbsMesh(
      new THREE.CylinderGeometry(jW * 0.62, jW * 0.62, jL + 1.5, 16, 1, true, -Math.PI * 0.38, Math.PI * 0.76),
      new THREE.MeshStandardMaterial({ color: 0x0ea5e9, roughness: 0.25, metalness: 0.2, transparent: true, opacity: 0.52, side: THREE.DoubleSide }),
      [0, Y.trussT - jW * 0.18, 0],
      'WBS-3-1-1',
      [0, 0, Math.PI / 2]
    );

    camPos = [jL * 0.72, 22, jL * 0.65];
    camTarget = [0, 7.5, 0];
    droneBounds = { rangeX: halfL + 4, radiusZ: jW / 2 + 5.0, centerY: 8.6, radiusY: 5.5 };
  }

  // ============================================================================
  // 4. SUNGAI / KANAL — 3 Bentang Lebar + Pilar Cutwater Pemecah Arus + Rip-Rap Scour
  // ============================================================================
  else if (archetype === 'sungai') {
    const sL = clamp(rawL * 0.85, 84, 108);
    const sW = clamp(rawW, 18, 24);
    const halfL = sL / 2;
    spanCount = 3;
    const spanL = sL / 3;
    const pierXs = [-halfL, -spanL / 2, spanL / 2, halfL];
    const Y = { pcT: 1.6, pierT: 8.6, bearT: 9.0, girdT: 10.9, slabT: 11.25, asphT: 11.38 };

    addGroundBase(THREE, addEnv, { size: 260, grass: true });
    // Aliran Sungai Lebar + Tebing + Rip-Rap pengaman scour
    const riverMesh = new THREE.Mesh(
      new THREE.PlaneGeometry(sL * 0.82, 180),
      new THREE.MeshStandardMaterial({ color: 0x0284c7, roughness: 0.12, metalness: 0.35, transparent: true, opacity: 0.78 })
    );
    riverMesh.rotation.x = -Math.PI / 2;
    riverMesh.position.set(0, 0.18, 0);
    addEnv(riverMesh);
    // Rip-rap / bronjong batu di kedua sisi tebing
    const ripMat = new THREE.MeshStandardMaterial({ color: 0x78716c, roughness: 0.96 });
    [-halfL + 3.5, halfL - 3.5].forEach(bx => {
      addEnv(box(7, 2.0, sW + 16), ripMat, [bx, 0.9, 0]);
    });

    // WBS-1-1-1 Fondasi Tiang Dalam Sungai & WBS-1-1-2 Pilecap
    pierXs.forEach(px => {
      [-sW * 0.36, -sW * 0.12, sW * 0.12, sW * 0.36].forEach(pz => {
        addWbsMesh(cyl(0.55, 0.62, 6.0), makeMat(DEFAULT_COLORS['WBS-1-1-1'], 0.9), [px, -3.0, pz], 'WBS-1-1-1');
      });
      addWbsMesh(box(4.2, Y.pcT, sW * 0.94), makeMat(DEFAULT_COLORS['WBS-1-1-2'], 0.85), [px, Y.pcT / 2, 0], 'WBS-1-1-2');
    });

    // WBS-1-2-1 Pilar Cutwater (berujung lancip pemecah arus) + Abutment
    const pH = Y.pierT - Y.pcT;
    [-spanL / 2, spanL / 2].forEach(px => {
      addWbsMesh(box(2.6, pH, sW * 0.84), makeMat(DEFAULT_COLORS['WBS-1-2-1'], 0.74), [px, Y.pcT + pH / 2, 0], 'WBS-1-2-1');
      // Ujung pemecah arus (cutwater) hulu & hilir
      [-sW * 0.42, sW * 0.42].forEach(cz => {
        addWbsMesh(cyl(1.3, 1.35, pH, 3), makeMat(DEFAULT_COLORS['WBS-1-2-1'], 0.74), [px, Y.pcT + pH / 2, cz], 'WBS-1-2-1', [0, cz > 0 ? 0 : Math.PI, 0]);
      });
      addWbsMesh(box(3.4, 1.0, sW * 0.96), makeMat(0xcfd8dc, 0.7), [px, Y.pierT - 0.5, 0], 'WBS-1-2-1');
    });
    [-halfL, halfL].forEach(px => {
      addWbsMesh(box(2.8, pH, sW + 0.8), makeMat(DEFAULT_COLORS['WBS-1-2-1'], 0.78), [px, Y.pcT + pH / 2, 0], 'WBS-1-2-1');
    });
    // WBS-1-3-2 Wing Wall & Pengaman Tebing
    [-1, 1].forEach(side => {
      [-sW / 2 - 0.4, sW / 2 + 0.4].forEach(pz => {
        addWbsMesh(box(8.5, 5.5, 0.65), makeMat(DEFAULT_COLORS['WBS-1-3-2'], 0.8), [side * (halfL + 4.8), Y.pcT + 2.75, pz], 'WBS-1-3-2');
      });
    });

    // 6 Gelagar Beton Prategang Bentang Sungai (WBS-2-1-1) + Bearing (WBS-2-4-1)
    const nG = 6;
    const gSp = (sW - 2.6) / (nG - 1);
    const gH = Y.girdT - Y.bearT;
    for (let i = 0; i < nG; i++) {
      const gz = -(sW - 2.6) / 2 + i * gSp;
      pierXs.forEach(px => {
        addWbsMesh(box(0.85, 0.4, 0.85), makeMat(DEFAULT_COLORS['WBS-2-4-1'], 0.4, 0.2), [px, Y.pierT + 0.2, gz], 'WBS-2-4-1');
      });
      addWbsMesh(box(sL, gH, 0.48), makeMat(DEFAULT_COLORS['WBS-2-1-1'], 0.62), [0, Y.bearT + gH / 2, gz], 'WBS-2-1-1');
      addWbsMesh(box(sL, 0.25, 1.05), makeMat(DEFAULT_COLORS['WBS-2-1-1'], 0.62), [0, Y.bearT + 0.125, gz], 'WBS-2-1-1');
    }
    // WBS-2-1-2 Diafragma Rapat
    for (let x = -halfL + 6; x <= halfL - 6; x += 8) {
      addWbsMesh(box(0.35, gH * 0.82, sW - 2.0), makeMat(DEFAULT_COLORS['WBS-2-1-2'], 0.7), [x, Y.bearT + gH / 2, 0], 'WBS-2-1-2');
    }
    // Lantai, Aspal 2 Arah, Median, Siar Muai, Railing
    addWbsMesh(box(sL, 0.35, sW), makeMat(DEFAULT_COLORS['WBS-2-2-1'], 0.85), [0, Y.girdT + 0.175, 0], 'WBS-2-2-1');
    [-sW * 0.24, sW * 0.24].forEach(az => {
      addWbsMesh(box(sL - 0.8, 0.13, sW * 0.41), makeMat(DEFAULT_COLORS['WBS-2-2-2'], 0.96), [0, Y.slabT + 0.065, az], 'WBS-2-2-2');
    });
    addWbsMesh(box(sL, 0.9, 0.85), makeMat(DEFAULT_COLORS['WBS-2-2-3'], 0.88), [0, Y.slabT + 0.45, 0], 'WBS-2-2-3');
    pierXs.forEach(px => {
      addWbsMesh(box(0.34, 0.2, sW), makeMat(DEFAULT_COLORS['WBS-2-3-1'], 0.4), [px, Y.slabT + 0.1, 0], 'WBS-2-3-1');
    });
    [-sW / 2 + 0.25, sW / 2 - 0.25].forEach(pz => {
      addWbsMesh(box(sL, 0.85, 0.42), makeMat(0xb0bec5, 0.78), [0, Y.slabT + 0.425, pz], 'WBS-3-1-1');
      addWbsMesh(box(sL, 0.1, 0.1), makeMat(DEFAULT_COLORS['WBS-3-1-1'], 0.4, 0.6), [0, Y.slabT + 1.2, pz], 'WBS-3-1-1');
      for (let x = -halfL; x <= halfL; x += 3) {
        addWbsMesh(box(0.1, 0.55, 0.1), makeMat(DEFAULT_COLORS['WBS-3-1-1'], 0.4, 0.6), [x, Y.slabT + 1.0, pz], 'WBS-3-1-1');
      }
    });
    camPos = [sL * 0.72, 34, sL * 0.68];
    camTarget = [0, 7.5, 0];
    droneBounds = { rangeX: halfL + 4, radiusZ: sW / 2 + 5.5, centerY: 10.6, radiusY: 7.8 };
  }

  // ============================================================================
  // 5. BOX CULVERT / UNDERPASS — Twin-Cell Box Beton Bertulang + Tol di Atas
  // ============================================================================
  else if (archetype === 'box_culvert') {
    const bL = clamp(rawL * 1.15, 26, 32);   // lebar lintasan underpass (arah X)
    const bW = clamp(rawW, 22, 28);          // panjang terowongan arah jalan tol di atas (arah Z)
    const cellH = 6.2;
    spanCount = 2; // Twin-cell

    addGroundBase(THREE, addEnv, { grass: true });
    // Jalan/saluran underpass yang menembus Box Culvert (arah X)
    addEnv(box(120, 0.08, bW * 0.7), new THREE.MeshStandardMaterial({ color: 0x475569, roughness: 0.9 }), [0, 0.03, 0]);
    // Timbunan oprit jalan tol di kiri-kanan box (arah Z)
    const embMat = new THREE.MeshStandardMaterial({ color: 0x86a37c, roughness: 0.94 });
    [-1, 1].forEach(side => {
      addEnv(box(bL + 4, cellH + 1.2, 42), embMat, [0, (cellH + 1.2) / 2, side * (bW / 2 + 21)]);
    });

    // WBS-1-1-1 Fondasi Dasar & WBS-1-1-2 Pelat Bawah (Apron & Bottom Slab)
    [-bL * 0.35, 0, bL * 0.35].forEach(px => {
      [-bW * 0.35, 0, bW * 0.35].forEach(pz => {
        addWbsMesh(cyl(0.45, 0.5, 3.8), makeMat(DEFAULT_COLORS['WBS-1-1-1'], 0.9), [px, -1.9, pz], 'WBS-1-1-1');
      });
    });
    addWbsMesh(box(bL + 6, 0.85, bW + 1.6), makeMat(DEFAULT_COLORS['WBS-1-1-2'], 0.85), [0, 0.425, 0], 'WBS-1-1-2');

    // WBS-1-2-1 Dinding Tegak Box Culvert (3 dinding: 2 luar + 1 pemisah tengah Twin-Cell)
    [-bW / 2 + 0.55, 0, bW / 2 - 0.55].forEach(pz => {
      addWbsMesh(box(bL, cellH, 0.95), makeMat(DEFAULT_COLORS['WBS-1-2-1'], 0.78), [0, 0.85 + cellH / 2, pz], 'WBS-1-2-1');
    });
    // WBS-1-3-2 Tembok Sayap (Wing Wall) Miring di Portal Masuk & Keluar (4 sudut)
    [-1, 1].forEach(sx => {
      [-1, 1].forEach(sz => {
        const ww = addWbsMesh(box(8.5, cellH * 0.88, 0.65), makeMat(DEFAULT_COLORS['WBS-1-3-2'], 0.8),
          [sx * (bL / 2 + 3.6), 0.85 + cellH * 0.44, sz * (bW / 2 + 1.6)], 'WBS-1-3-2');
        ww.rotation.y = sx * sz * -0.42;
      });
    });

    // WBS-2-1-1 Pelat Atas & Headwall Struktural Box Culvert + WBS-2-1-2 Haunch Pengaku
    addWbsMesh(box(bL, 0.95, bW), makeMat(DEFAULT_COLORS['WBS-2-1-1'], 0.72), [0, 0.85 + cellH + 0.475, 0], 'WBS-2-1-1');
    [-bL / 2 + 0.45, bL / 2 - 0.45].forEach(hx => {
      addWbsMesh(box(0.85, 1.35, bW + 1.2), makeMat(DEFAULT_COLORS['WBS-2-1-2'], 0.72), [hx, 0.85 + cellH + 1.0, 0], 'WBS-2-1-2');
    });

    // WBS-2-4-1 Bantalan / Elastomer Joint Strip & WBS-2-3-1 Siar Muai
    [-bL / 2, bL / 2].forEach(px => {
      addWbsMesh(box(0.4, 0.25, bW), makeMat(DEFAULT_COLORS['WBS-2-4-1'], 0.45), [px, 0.85 + cellH + 0.05, 0], 'WBS-2-4-1');
      addWbsMesh(box(0.32, 0.22, bW), makeMat(DEFAULT_COLORS['WBS-2-3-1'], 0.4), [px, 0.85 + cellH + 1.25, 0], 'WBS-2-3-1');
    });

    // WBS-2-2-1 Pelat Jalan di Atas, WBS-2-2-2 Aspal Tol Melintang (sumbu Z!), WBS-2-2-3 Median/Kerb, WBS-3-1-1 Guard Rail
    const topY = 0.85 + cellH + 0.95;
    addWbsMesh(box(bL - 1.2, 0.35, bW + 40), makeMat(DEFAULT_COLORS['WBS-2-2-1'], 0.85), [0, topY + 0.175, 0], 'WBS-2-2-1');
    addWbsMesh(box(bL - 3.0, 0.14, bW + 40), makeMat(DEFAULT_COLORS['WBS-2-2-2'], 0.96), [0, topY + 0.42, 0], 'WBS-2-2-2');
    addWbsMesh(box(0.85, 0.9, bW + 40), makeMat(DEFAULT_COLORS['WBS-2-2-3'], 0.86), [0, topY + 0.85, 0], 'WBS-2-2-3');
    [-bL / 2 + 0.5, bL / 2 - 0.5].forEach(gx => {
      addWbsMesh(box(0.35, 1.05, bW + 40), makeMat(DEFAULT_COLORS['WBS-3-1-1'], 0.5, 0.4), [gx, topY + 0.9, 0], 'WBS-3-1-1');
    });

    camPos = [42, 24, 42];
    camTarget = [0, 4.8, 0];
    droneBounds = { rangeX: bL * 0.72, radiusZ: bW * 0.5 + 6, centerY: 6.5, radiusY: 4.5 };
  }

  // ============================================================================
  // 6. FLYOVER REL KERETA API — PC-U Girder Komposit 4 Bentang + Double-Track Rel & LAA
  // ============================================================================
  else if (archetype === 'flyover') {
    const fL = clamp(rawL * 0.8, 108, 128);
    const fW = clamp(rawW, 15.5, 18.5);
    const halfL = fL / 2;
    spanCount = 4;
    const spanL = fL / 4;
    const pierXs = [-halfL, -spanL, 0, spanL, halfL];
    // Clearance tinggi melangkahi catenary LAA kereta api!
    const Y = { pcT: 1.5, pierT: 10.8, bearT: 11.2, girdT: 13.0, slabT: 13.35, asphT: 13.48 };

    addGroundBase(THREE, addEnv, { size: 280, grass: false });
    addEnvRailway(THREE, addEnv, { length: 180 });

    // WBS-1-1-1 Fondasi & WBS-1-1-2 Pilecap
    pierXs.forEach(px => {
      [-fW * 0.34, 0, fW * 0.34].forEach(pz => {
        addWbsMesh(cyl(0.55, 0.62, 5.2), makeMat(DEFAULT_COLORS['WBS-1-1-1'], 0.9), [px, -2.6, pz], 'WBS-1-1-1');
      });
      addWbsMesh(box(3.8, Y.pcT, fW * 0.9), makeMat(DEFAULT_COLORS['WBS-1-1-2'], 0.85), [px, Y.pcT / 2, 0], 'WBS-1-1-2');
    });

    // WBS-1-2-1 Pilar Portal Tinggi (2 kolom + balok kepala) melangkahi rel + Abutment
    const pH = Y.pierT - Y.pcT;
    [-spanL, 0, spanL].forEach(px => {
      [-fW * 0.32, fW * 0.32].forEach(pz => {
        addWbsMesh(box(2.1, pH - 1.2, 2.1), makeMat(DEFAULT_COLORS['WBS-1-2-1'], 0.72), [px, Y.pcT + (pH - 1.2) / 2, pz], 'WBS-1-2-1');
      });
      addWbsMesh(box(2.6, 1.3, fW * 0.94), makeMat(0xcfd8dc, 0.7), [px, Y.pierT - 0.65, 0], 'WBS-1-2-1');
    });
    [-halfL, halfL].forEach(px => {
      addWbsMesh(box(2.5, pH, fW + 0.6), makeMat(DEFAULT_COLORS['WBS-1-2-1'], 0.78), [px, Y.pcT + pH / 2, 0], 'WBS-1-2-1');
    });
    // WBS-1-3-2 Wing Wall
    [-1, 1].forEach(side => {
      [-fW / 2 - 0.3, fW / 2 + 0.3].forEach(pz => {
        addWbsMesh(box(9.5, 6.5, 0.6), makeMat(DEFAULT_COLORS['WBS-1-3-2'], 0.8), [side * (halfL + 5.4), Y.pcT + 3.25, pz], 'WBS-1-3-2');
      });
    });

    // WBS-2-1-1 Gelagar PC-U Girder (3 trough U-girders: bottom + left/right inclined webs) + Bearing (WBS-2-4-1)
    const nU = 3;
    const uSp = (fW - 4.4) / (nU - 1);
    const gH = Y.girdT - Y.bearT;
    for (let i = 0; i < nU; i++) {
      const uz = -(fW - 4.4) / 2 + i * uSp;
      pierXs.forEach(px => {
        addWbsMesh(box(0.9, 0.4, 1.2), makeMat(DEFAULT_COLORS['WBS-2-4-1'], 0.4, 0.25), [px, Y.pierT + 0.2, uz], 'WBS-2-4-1');
      });
      // U-trough bottom flange + 2 outer webs
      addWbsMesh(box(fL, 0.34, 2.2), makeMat(DEFAULT_COLORS['WBS-2-1-1'], 0.62), [0, Y.bearT + 0.17, uz], 'WBS-2-1-1');
      [-1.05, 1.05].forEach(wz => {
        addWbsMesh(box(fL, gH, 0.32), makeMat(0x64748b, 0.6), [0, Y.bearT + gH / 2, uz + wz], 'WBS-2-1-1');
      });
    }
    // WBS-2-1-2 Diafragma Antar U-Girder
    for (let x = -halfL + 8; x <= halfL - 8; x += 10) {
      addWbsMesh(box(0.38, gH * 0.8, fW - 2.0), makeMat(DEFAULT_COLORS['WBS-2-1-2'], 0.7), [x, Y.bearT + gH / 2, 0], 'WBS-2-1-2');
    }
    // Lantai, Aspal, Trotoar, Siar Muai, Parapet + Pagar Pengaman Koridor Rel
    addWbsMesh(box(fL, 0.35, fW), makeMat(DEFAULT_COLORS['WBS-2-2-1'], 0.85), [0, Y.girdT + 0.175, 0], 'WBS-2-2-1');
    addWbsMesh(box(fL - 0.8, 0.12, fW - 2.4), makeMat(DEFAULT_COLORS['WBS-2-2-2'], 0.96), [0, Y.slabT + 0.06, 0], 'WBS-2-2-2');
    [-fW / 2 + 0.65, fW / 2 - 0.65].forEach(pz => {
      addWbsMesh(box(fL, 0.26, 1.1), makeMat(DEFAULT_COLORS['WBS-2-2-3'], 0.88), [0, Y.slabT + 0.13, pz], 'WBS-2-2-3');
    });
    pierXs.forEach(px => {
      addWbsMesh(box(0.35, 0.22, fW), makeMat(DEFAULT_COLORS['WBS-2-3-1'], 0.4), [px, Y.slabT + 0.11, 0], 'WBS-2-3-1');
    });
    [-fW / 2 + 0.22, fW / 2 - 0.22].forEach(pz => {
      addWbsMesh(box(fL, 1.0, 0.38), makeMat(0xb0bec5, 0.78), [0, Y.slabT + 0.5, pz], 'WBS-3-1-1');
      addWbsMesh(box(fL, 1.7, 0.05), new THREE.MeshStandardMaterial({ color: 0xdc2626, roughness: 0.4, metalness: 0.5, transparent: true, opacity: 0.32 }), [0, Y.slabT + 1.85, pz], 'WBS-3-1-1');
      for (let x = -halfL; x <= halfL; x += 4) {
        addWbsMesh(box(0.09, 1.85, 0.09), makeMat(DEFAULT_COLORS['WBS-3-1-1'], 0.4, 0.55), [x, Y.slabT + 1.9, pz], 'WBS-3-1-1');
      }
    });
    camPos = [fL * 0.66, 38, fL * 0.62];
    camTarget = [0, 9.5, 0];
    droneBounds = { rangeX: halfL + 4, radiusZ: fW / 2 + 5.0, centerY: 13.0, radiusY: 8.5 };
  }

  // ============================================================================
  // 7. LOCAL ROAD — Jembatan Jalan Lokal Beton Bertulang (T-Beam Kompak)
  // ============================================================================
  else {
    const lL = clamp(rawL, 38, 60);
    const lW = clamp(rawW, 9.0, 12.5);
    const halfL = lL / 2;
    spanCount = 2;
    const Y = { pcT: 1.2, pierT: 6.2, bearT: 6.5, girdT: 7.75, slabT: 8.05, asphT: 8.15, trotT: 8.32 };

    addGroundBase(THREE, addEnv, { grass: true });
    // Jalan lokal / saluran sekunder di bawah
    addEnv(box(14, 0.08, 130), new THREE.MeshStandardMaterial({ color: 0x475569, roughness: 0.9 }), [0, 0.03, 0]);
    [-halfL, 0, halfL].forEach(px => {
      [-lW * 0.32, lW * 0.32].forEach(pz => {
        addWbsMesh(cyl(0.38, 0.42, 4.2), makeMat(DEFAULT_COLORS['WBS-1-1-1'], 0.9), [px, -2.1, pz], 'WBS-1-1-1');
      });
      addWbsMesh(box(2.8, Y.pcT, lW + 0.4), makeMat(DEFAULT_COLORS['WBS-1-1-2'], 0.85), [px, Y.pcT / 2, 0], 'WBS-1-1-2');
    });

    const pH = Y.pierT - Y.pcT;
    addWbsMesh(box(1.8, pH, lW * 0.72), makeMat(DEFAULT_COLORS['WBS-1-2-1'], 0.76), [0, Y.pcT + pH / 2, 0], 'WBS-1-2-1');
    [-halfL, halfL].forEach(px => {
      addWbsMesh(box(2.0, pH, lW + 0.5), makeMat(DEFAULT_COLORS['WBS-1-2-1'], 0.78), [px, Y.pcT + pH / 2, 0], 'WBS-1-2-1');
    });
    [-1, 1].forEach(side => {
      [-lW / 2 - 0.3, lW / 2 + 0.3].forEach(pz => {
        addWbsMesh(box(6.5, 4.2, 0.5), makeMat(DEFAULT_COLORS['WBS-1-3-2'], 0.8), [side * (halfL + 3.8), Y.pcT + 2.1, pz], 'WBS-1-3-2');
      });
    });

    // 4 Gelagar T-Beam Beton Bertulang (WBS-2-1-1) + Bearing (WBS-2-4-1)
    const nT = 4;
    const tSp = (lW - 2.2) / (nT - 1);
    const gH = Y.girdT - Y.bearT;
    for (let i = 0; i < nT; i++) {
      const gz = -(lW - 2.2) / 2 + i * tSp;
      [-halfL, 0, halfL].forEach(px => {
        addWbsMesh(box(0.65, 0.3, 0.65), makeMat(DEFAULT_COLORS['WBS-2-4-1'], 0.4, 0.2), [px, Y.pierT + 0.15, gz], 'WBS-2-4-1');
      });
      addWbsMesh(box(lL, gH, 0.45), makeMat(DEFAULT_COLORS['WBS-2-1-1'], 0.72), [0, Y.bearT + gH / 2, gz], 'WBS-2-1-1');
    }
    for (let x = -halfL + 5; x <= halfL - 5; x += 6) {
      addWbsMesh(box(0.3, gH * 0.75, lW - 1.8), makeMat(DEFAULT_COLORS['WBS-2-1-2'], 0.75), [x, Y.bearT + gH / 2, 0], 'WBS-2-1-2');
    }
    addWbsMesh(box(lL, 0.3, lW), makeMat(DEFAULT_COLORS['WBS-2-2-1'], 0.85), [0, Y.girdT + 0.15, 0], 'WBS-2-2-1');
    addWbsMesh(box(lL - 0.6, 0.1, lW - 2.2), makeMat(DEFAULT_COLORS['WBS-2-2-2'], 0.96), [0, Y.slabT + 0.05, 0], 'WBS-2-2-2');
    [-lW / 2 + 0.55, lW / 2 - 0.55].forEach(pz => {
      addWbsMesh(box(lL, 0.24, 1.0), makeMat(DEFAULT_COLORS['WBS-2-2-3'], 0.9), [0, Y.slabT + 0.12, pz], 'WBS-2-2-3');
    });
    [-halfL, 0, halfL].forEach(px => {
      addWbsMesh(box(0.24, 0.16, lW), makeMat(DEFAULT_COLORS['WBS-2-3-1'], 0.4), [px, Y.slabT + 0.08, 0], 'WBS-2-3-1');
    });
    // Sandaran Pipa Baja 2 Tingkat + Tiang Beton (WBS-3-1-1)
    [-lW / 2 + 0.15, lW / 2 - 0.15].forEach(pz => {
      for (let x = -halfL; x <= halfL; x += 2.5) {
        addWbsMesh(box(0.2, 1.05, 0.2), makeMat(0xb0bec5, 0.8), [x, Y.trotT + 0.525, pz], 'WBS-3-1-1');
      }
      [Y.trotT + 0.42, Y.trotT + 0.88].forEach(ry => {
        addWbsMesh(cyl(0.055, 0.055, lL, 10), makeMat(DEFAULT_COLORS['WBS-3-1-1'], 0.35, 0.65), [0, ry, pz], 'WBS-3-1-1', [0, 0, Math.PI / 2]);
      });
    });
    camPos = [lL * 0.85, 24, lL * 0.78];
    camTarget = [0, 5.5, 0];
    droneBounds = { rangeX: halfL + 4, radiusZ: lW / 2 + 4.5, centerY: 7.5, radiusY: 5.5 };
  }

  return {
    archetype,
    meta,
    spanCount,
    camPos,
    camTarget,
    droneBounds,
  };
}
