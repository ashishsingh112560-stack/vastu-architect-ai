(function () {
  let mode = 'rendered';
  let isDusk = false;

  const wrap = document.getElementById('gl-canvas-wrap');
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#EAE0C8');

  const camera = new THREE.PerspectiveCamera(40, wrap.clientWidth / Math.max(1, wrap.clientHeight), 0.1, 300);
  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setSize(wrap.clientWidth, wrap.clientHeight);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  wrap.appendChild(renderer.domElement);

  const controls = new THREE.OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.maxPolarAngle = Math.PI / 2.04;

  scene.add(new THREE.AmbientLight(0xFFFDF8, 0.78));
  const sun = new THREE.DirectionalLight(0xFFF2DA, 1.25);
  sun.position.set(16, 22, 14);
  sun.castShadow = true;
  sun.shadow.mapSize.width = 1024;
  sun.shadow.mapSize.height = 1024;
  scene.add(sun);

  const shadowPlane = new THREE.Mesh(
    new THREE.PlaneGeometry(120, 120),
    new THREE.ShadowMaterial({ opacity: 0.22 })
  );
  shadowPlane.rotation.x = -Math.PI / 2;
  shadowPlane.receiveShadow = true;
  scene.add(shadowPlane);

  const modelRoot = new THREE.Group();
  scene.add(modelRoot);
  let floorGroups = [];

  function buildPlan(wFt, lFt, bhk, floors, budget) {
    const wM = wFt * 0.3048 * 0.78;
    const lM = lFt * 0.3048 * 0.78;
    const hasPark = budget >= 25;
    const hasPool = budget >= 60;
    const hasTheater = budget >= 90;

    const c1 = wM * 0.34, c2 = wM * 0.34, c3 = wM - c1 - c2;
    const rs = lM * 0.45, rn = lM - rs;
    const rooms = [
      { name: 'Car Parking', x: 0, y: rs, w: c1 * 0.6, l: rn, floor: 1, zone: 'NW', type: hasPark ? 'park' : 'bath' },
      { name: 'Bath / WC', x: c1 * 0.6, y: rs, w: c1 * 0.4, l: rn, floor: 1, zone: 'NW', type: 'bath' },
      { name: 'Living Room', x: c1, y: rs, w: c2, l: rn, floor: 1, zone: 'N', type: 'living' },
      { name: hasPool ? 'Swimming Pool' : 'Dining Area', x: c1 + c2, y: rs, w: c3 * 0.7, l: rn, floor: 1, zone: 'NE', type: hasPool ? 'pool' : 'dining' },
      { name: 'Puja Room', x: c1 + c2 + c3 * 0.7, y: rs, w: c3 * 0.3, l: rn, floor: 1, zone: 'NE', type: 'puja' },
      { name: 'Master Suite', x: 0, y: 0, w: c1, l: rs, floor: 1, zone: 'SW', type: 'bed' },
      { name: 'Staircase', x: c1, y: 0, w: c2, l: rs, floor: 1, zone: 'S', type: 'stair' },
      { name: 'Kitchen', x: c1 + c2, y: 0, w: c3, l: rs, floor: 1, zone: 'SE', type: 'kitchen' }
    ];

    if (floors >= 2) {
      rooms.push(
        { name: hasTheater ? 'Home Theater' : 'Lounge', x: c1, y: rs, w: c2, l: rn, floor: 2, zone: 'N', type: hasTheater ? 'theater' : 'living' },
        { name: 'Master Suite 2F', x: 0, y: 0, w: c1, l: rs, floor: 2, zone: 'SW', type: 'bed' },
        { name: 'Bedroom 2', x: 0, y: rs, w: c1, l: rn, floor: 2, zone: 'NW', type: 'bed' },
        { name: 'Stair Shaft', x: c1, y: 0, w: c2, l: rs, floor: 2, zone: 'S', type: 'stair' },
        { name: 'Bedroom 3', x: c1 + c2, y: 0, w: c3, l: rs, floor: 2, zone: 'SE', type: 'bed' },
        { name: 'Balcony', x: c1 + c2, y: rs, w: c3, l: rn, floor: 2, zone: 'NE', type: 'balcony' }
      );
    }
    if (floors >= 3) {
      rooms.push(
        { name: 'Studio / Gym', x: 0, y: 0, w: c1, l: rs, floor: 3, zone: 'SW', type: 'bed' },
        { name: 'Roof Terrace', x: 0, y: rs, w: wM, l: rn, floor: 3, zone: 'N', type: 'balcony' },
        { name: 'Stair Headroom', x: c1, y: 0, w: c2, l: rs, floor: 3, zone: 'S', type: 'stair' },
        { name: 'Store & Util', x: c1 + c2, y: 0, w: c3, l: rs, floor: 3, zone: 'SE', type: 'store' }
      );
    }
    return { wM, lM, rooms, hasPark, hasPool, hasTheater, floors, budget };
  }

  function renderAll() {
    const wFt = parseFloat(document.getElementById('in-w').value) || 40;
    const lFt = parseFloat(document.getElementById('in-l').value) || 60;
    const bhk = parseInt(document.getElementById('in-bhk').value, 10) || 4;
    const floors = Math.max(1, Math.min(3, parseInt(document.getElementById('in-floors').value, 10) || 2));
    const budget = parseFloat(document.getElementById('in-budget').value) || 110;

    const plan = buildPlan(wFt, lFt, bhk, floors, budget);
    const builtSqft = Math.round(plan.wM * plan.lM * floors * 1.18 * 10.7639);
    const rate = budget > 85 ? 2950 : (budget >= 40 ? 2150 : 1650);
    const totalCost = builtSqft * rate + (plan.hasPool ? 750000 : 0) + (plan.hasTheater ? 650000 : 0);

    document.getElementById('kpi-vastu').innerText = (91.5 + (plan.hasPool ? 2.5 : 0)).toFixed(1) + '/100';
    document.getElementById('kpi-area').innerText = builtSqft.toLocaleString() + ' sq.ft';
    document.getElementById('kpi-cost').innerText = totalCost >= 10000000
      ? '₹ ' + (totalCost / 10000000).toFixed(2) + ' Cr'
      : '₹ ' + (totalCost / 100000).toFixed(2) + ' L';
    const am = [plan.hasPark && 'Parking', plan.hasPool && 'Pool', plan.hasTheater && 'Cinema'].filter(Boolean);
    document.getElementById('kpi-amenities').innerText = am.length ? am.join(' • ') : 'Standard Core';

    // Draw 2D Ground Plan SVG
    const svg = document.getElementById('svg-plan');
    svg.innerHTML = '';
    svg.setAttribute('viewBox', `-0.8 -0.8 ${plan.wM + 1.6} ${plan.lM + 1.6}`);
    const ink = isDusk ? '#F4F2ED' : '#1E1B18';
    const pri = isDusk ? '#D96B27' : '#B84A27';

    plan.rooms.filter(r => r.floor === 1).forEach(r => {
      const ry = plan.lM - (r.y + r.l);
      const rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
      rect.setAttribute('x', r.x); rect.setAttribute('y', ry);
      rect.setAttribute('width', r.w); rect.setAttribute('height', r.l);
      rect.setAttribute('fill', r.type === 'pool' ? 'rgba(0,168,198,0.28)' : 'rgba(181,130,37,0.10)');
      rect.setAttribute('stroke', ink); rect.setAttribute('stroke-width', '0.10');
      svg.appendChild(rect);

      const txt = document.createElementNS('http://www.w3.org/2000/svg', 'text');
      txt.setAttribute('x', r.x + r.w / 2); txt.setAttribute('y', ry + r.l / 2);
      txt.setAttribute('font-size', Math.min(r.w, r.l) * 0.16);
      txt.setAttribute('fill', r.type === 'pool' ? pri : ink);
      txt.setAttribute('text-anchor', 'middle'); txt.setAttribute('dominant-baseline', 'middle');
      txt.setAttribute('font-family', 'JetBrains Mono, monospace');
      txt.textContent = r.name;
      svg.appendChild(txt);
    });

    // Rebuild 3D
    while (modelRoot.children.length) modelRoot.remove(modelRoot.children[0]);
    floorGroups = [];
    for (let f = 0; f < floors; f++) {
      const fg = new THREE.Group();
      fg.userData = { targetY: f * (mode === 'exploded' ? 5.5 : 3.0) };
      fg.position.y = fg.userData.targetY;
      modelRoot.add(fg);
      floorGroups.push(fg);
    }

    const wallMat = new THREE.MeshStandardMaterial({ color: isDusk ? 0xD8D3C8 : 0xF7F3E9, roughness: 0.8 });
    const slabMat = new THREE.MeshStandardMaterial({ color: 0xDDD2BE, roughness: 0.5 });
    const wireMat = new THREE.LineBasicMaterial({ color: isDusk ? 0xE5A93C : 0x1E1B18 });

    plan.rooms.forEach(r => {
      const fg = floorGroups[r.floor - 1];
      if (!fg) return;
      const cx = r.x + r.w / 2 - plan.wM / 2;
      const cz = r.y + r.l / 2 - plan.lM / 2;
      const rg = new THREE.Group();
      rg.position.set(cx, 0, cz);

      if (mode !== 'wireframe') {
        const slab = new THREE.Mesh(
          new THREE.BoxGeometry(r.w, 0.12, r.l),
          r.type === 'pool' ? new THREE.MeshStandardMaterial({ color: 0x00A8C6 }) : slabMat
        );
        slab.position.y = 0.06; slab.receiveShadow = true;
        rg.add(slab);

        const h = 1.4;
        [[r.w, h, 0.12, 0, h / 2, -r.l / 2], [0.12, h, r.l, -r.w / 2, h / 2, 0]].forEach(([w, hh, d, x, y, z]) => {
          const wm = new THREE.Mesh(new THREE.BoxGeometry(w, hh, d), wallMat);
          wm.position.set(x, y, z); wm.castShadow = true;
          rg.add(wm);
        });
      }

      const edges = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(r.w, 2.5, r.l)), wireMat);
      edges.position.y = 1.25;
      rg.add(edges);
      fg.add(rg);
    });

    camera.position.set(plan.wM * 1.4, Math.max(11, floors * 5), plan.lM * 1.5);
    controls.target.set(0, floors * 1.2, 0);
    controls.update();
  }

  document.getElementById('btn-generate').addEventListener('click', renderAll);
  document.querySelectorAll('[data-mode]').forEach(b => {
    b.addEventListener('click', () => {
      mode = b.getAttribute('data-mode');
      document.querySelectorAll('[data-mode]').forEach(x => x.classList.remove('active'));
      b.classList.add('active');
      document.getElementById('badge-mode').innerText = mode.toUpperCase();
      renderAll();
    });
  });

  document.getElementById('btn-theme').addEventListener('click', (e) => {
    isDusk = !isDusk;
    document.body.classList.toggle('dusk', isDusk);
    e.target.innerText = isDusk ? '📜 Vellum Plate' : '🌙 Evening Dusk';
    scene.background = new THREE.Color(isDusk ? '#0E1218' : '#EAE0C8');
    renderAll();
  });

  window.addEventListener('resize', () => {
    camera.aspect = wrap.clientWidth / Math.max(1, wrap.clientHeight);
    camera.updateProjectionMatrix();
    renderer.setSize(wrap.clientWidth, wrap.clientHeight);
  });

  renderAll();
  (function loop() {
    requestAnimationFrame(loop);
    floorGroups.forEach(fg => { fg.position.y += (fg.userData.targetY - fg.position.y) * 0.12; });
    controls.update();
    renderer.render(scene, camera);
  })();
})();
