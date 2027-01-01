
"use client";

import { useEffect, useRef } from "react";
import * as THREE from "three";

interface StarfieldBackgroundProps {
  className?: string;
  opacity?: number;
  interactive?: boolean;
}

export default function StarfieldBackground({
  className = "",
  opacity = 1,
  interactive = true,
}: StarfieldBackgroundProps) {
  const containerRef = useRef<HTMLDivElement>(null);

  const settingsRef = useRef({
    opacity,
    interactive,
  });

  // Update settings without rebuilding the Three.js scene.
  useEffect(() => {
    settingsRef.current.opacity = opacity;
    settingsRef.current.interactive = interactive;
  }, [opacity, interactive]);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    let animationId = 0;
    let disposed = false;

    const reducedMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)"
    ).matches;

    // Scene
    const scene = new THREE.Scene();
    scene.background = null;

    const camera = new THREE.PerspectiveCamera(
      55,
      1,
      0.1,
      100
    );

    camera.position.z = 8;

    const renderer = new THREE.WebGLRenderer({
      alpha: true,
      antialias: true,
      powerPreference: "high-performance",
    });

    renderer.setPixelRatio(
      Math.min(window.devicePixelRatio, 2)
    );

    renderer.setClearColor(0x000000, 0);

    renderer.domElement.style.width = "100%";
    renderer.domElement.style.height = "100%";
    renderer.domElement.style.display = "block";

    container.appendChild(renderer.domElement);

    // Nebula background
    const nebulaGeometry = new THREE.PlaneGeometry(2, 2);

    const nebulaMaterial = new THREE.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      uniforms: {
        uTime: { value: 0 },
        uOpacity: { value: settingsRef.current.opacity },
      },

      vertexShader: `
        varying vec2 vUv;

        void main() {
          vUv = uv;
          gl_Position = vec4(position, 1.0);
        }
      `,

      fragmentShader: `
        uniform float uTime;
        uniform float uOpacity;

        varying vec2 vUv;

        float glow(vec2 uv, vec2 center, float radius) {
          float d = length(uv - center);
          return exp(-d * d / radius);
        }

        void main() {
          vec2 uv = vUv;
          float t = uTime * 0.025;

          float blue = glow(
            uv,
            vec2(0.18 + sin(t) * 0.04, 0.75),
            0.10
          );

          float green = glow(
            uv,
            vec2(0.85, 0.2 + cos(t) * 0.04),
            0.12
          );

          float cyan = glow(
            uv,
            vec2(0.55, 0.55),
            0.28
          );

          // Very dark navy atmosphere
          vec3 color = vec3(0.006, 0.007, 0.022);

          // Subtle blue and green nebula
          color += vec3(0.025, 0.045, 0.14)
            * blue * 0.35;

          color += vec3(0.012, 0.065, 0.045)
            * green * 0.20;

          color += vec3(0.012, 0.045, 0.075)
            * cyan * 0.15;

          float alpha = clamp(
            max(max(blue, green), cyan) * 0.32,
            0.0,
            0.32
          ) * uOpacity;

          gl_FragColor = vec4(color, alpha);
        }
      `,
    });

    const nebula = new THREE.Mesh(
      nebulaGeometry,
      nebulaMaterial
    );

    nebula.position.z = -12;
    nebula.scale.set(20, 12, 1);

    scene.add(nebula);

    // Stars
    const STAR_COUNT = 4200;

    const positions = new Float32Array(STAR_COUNT * 3);
    const sizes = new Float32Array(STAR_COUNT);
    const phases = new Float32Array(STAR_COUNT);
    const colors = new Float32Array(STAR_COUNT * 3);
    const brightness = new Float32Array(STAR_COUNT);

    const palette = [
      new THREE.Color("#aef6cf"),
      new THREE.Color("#5fe6a0"),
      new THREE.Color("#eafff2"),
      new THREE.Color("#aee9ff"),
    ];

    for (let i = 0; i < STAR_COUNT; i++) {
      const index = i * 3;

      positions[index] =
        (Math.random() - 0.5) * 32;

      positions[index + 1] =
        (Math.random() - 0.5) * 20;

      positions[index + 2] =
        (Math.random() - 0.5) * 25;

      sizes[i] = 0.7 + Math.pow(Math.random(), 1.4) * 2.5;

      phases[i] = Math.random() * Math.PI * 2;

      brightness[i] = 0.85 + Math.random() * 0.5;

      const color =
        palette[Math.floor(Math.random() * palette.length)];

      colors[index] = color.r;
      colors[index + 1] = color.g;
      colors[index + 2] = color.b;
    }

    const starGeometry = new THREE.BufferGeometry();

    starGeometry.setAttribute(
      "position",
      new THREE.BufferAttribute(positions, 3)
    );

    starGeometry.setAttribute(
      "aSize",
      new THREE.BufferAttribute(sizes, 1)
    );

    starGeometry.setAttribute(
      "aPhase",
      new THREE.BufferAttribute(phases, 1)
    );

    starGeometry.setAttribute(
      "aColor",
      new THREE.BufferAttribute(colors, 3)
    );

    starGeometry.setAttribute(
      "aBrightness",
      new THREE.BufferAttribute(brightness, 1)
    );

    const starMaterial = new THREE.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,

      uniforms: {
        uTime: { value: 0 },
        uOpacity: { value: settingsRef.current.opacity },
        uMouse: { value: new THREE.Vector2(0, 0) },
        uInteractive: {
          value: settingsRef.current.interactive ? 1 : 0,
        },
      },

      vertexShader: `
        uniform float uTime;
        uniform vec2 uMouse;
        uniform float uInteractive;

        attribute float aSize;
        attribute float aPhase;
        attribute vec3 aColor;
        attribute float aBrightness;

        varying vec3 vColor;
        varying float vAlpha;

        void main() {
          vec3 pos = position;

          // Gentle star movement
          pos.x += sin(uTime * 0.3 + aPhase) * 0.12;

          pos.y += cos(uTime * 0.2 + aPhase) * 0.1;

          // Mouse interaction
          vec2 mouseDistance = pos.xy - uMouse * 8.0;

          float distanceToMouse = length(mouseDistance);

          float influence = smoothstep(
            3.0,
            0.0,
            distanceToMouse
          );

          pos.xy += normalize(mouseDistance + 0.001)
            * influence * uInteractive * 0.45;

          vec4 mvPosition = modelViewMatrix *
            vec4(pos, 1.0);

          gl_Position = projectionMatrix * mvPosition;

          // Twinkle
          float twinkle = 0.72 + 0.28 *
            sin(uTime * 1.5 + aPhase);

          gl_PointSize = aSize * twinkle *
            (50.0 / -mvPosition.z);

          vColor = aColor * aBrightness;
          vAlpha = twinkle;
        }
      `,

      fragmentShader: `
        uniform float uOpacity;

        varying vec3 vColor;
        varying float vAlpha;

        void main() {
          vec2 uv = gl_PointCoord - 0.5;

          float d = length(uv);

          if (d > 0.5) discard;

          // Outer glow
          float glow = exp(-d * 9.0);

          // Bright center
          float core = exp(-d * 42.0);

          // Star light
          vec3 color = vColor * (
            glow * 0.9 + core * 2.2
          );

          color *= 1.35;

          float alpha = (
            glow * 0.65 + core * 0.8
          ) * vAlpha * uOpacity;

          gl_FragColor = vec4(color, alpha);
        }
      `,
    });

    const stars = new THREE.Points(
      starGeometry,
      starMaterial
    );

    scene.add(stars);

    // Mouse interaction
    const mouse = new THREE.Vector2();
    const targetMouse = new THREE.Vector2();

    const handleMouseMove = (event: MouseEvent) => {
      const rect = container.getBoundingClientRect();

      if (!rect.width || !rect.height) return;

      targetMouse.x =
        ((event.clientX - rect.left) / rect.width) * 2 - 1;

      targetMouse.y =
        -((event.clientY - rect.top) / rect.height) * 2 + 1;
    };

    window.addEventListener("mousemove", handleMouseMove);

    // Resize
    const resizeObserver = new ResizeObserver(() => {
      if (disposed) return;

      const width = container.clientWidth;
      const height = container.clientHeight;

      if (!width || !height) return;

      camera.aspect = width / height;
      camera.updateProjectionMatrix();

      renderer.setSize(width, height);
    });

    resizeObserver.observe(container);

    const initialWidth = container.clientWidth;
    const initialHeight = container.clientHeight;

    if (initialWidth && initialHeight) {
      camera.aspect = initialWidth / initialHeight;
      camera.updateProjectionMatrix();

      renderer.setSize(initialWidth, initialHeight);
    }

    // Animation
    const clock = new THREE.Clock();

    const animate = () => {
      if (disposed) return;

      animationId = requestAnimationFrame(animate);

      const elapsed = clock.getElapsedTime();

      const currentOpacity = settingsRef.current.opacity;
      const isInteractive = settingsRef.current.interactive;

      nebulaMaterial.uniforms.uTime.value = elapsed;
      nebulaMaterial.uniforms.uOpacity.value = currentOpacity;

      starMaterial.uniforms.uTime.value = elapsed;
      starMaterial.uniforms.uOpacity.value = currentOpacity;

      starMaterial.uniforms.uInteractive.value =
        isInteractive ? 1 : 0;

      if (!reducedMotion) {
        mouse.lerp(targetMouse, 0.035);

        camera.position.x +=
          (mouse.x * 0.18 - camera.position.x) * 0.025;

        camera.position.y +=
          (mouse.y * 0.18 - camera.position.y) * 0.025;

        stars.rotation.z =
          Math.sin(elapsed * 0.05) * 0.015;
      }

      starMaterial.uniforms.uMouse.value.copy(mouse);

      renderer.render(scene, camera);
    };

    animate();

    // Cleanup
    return () => {
      disposed = true;

      cancelAnimationFrame(animationId);

      resizeObserver.disconnect();

      window.removeEventListener(
        "mousemove",
        handleMouseMove
      );

      starGeometry.dispose();
      starMaterial.dispose();

      nebulaGeometry.dispose();
      nebulaMaterial.dispose();

      renderer.dispose();

      if (container.contains(renderer.domElement)) {
        container.removeChild(renderer.domElement);
      }
    };
  }, []);

  return (
    <div
      ref={containerRef}
      aria-hidden="true"
      className={`absolute inset-0 overflow-hidden pointer-events-none ${className}`}
      style={{ zIndex: 0 }}
    />
  );
}
