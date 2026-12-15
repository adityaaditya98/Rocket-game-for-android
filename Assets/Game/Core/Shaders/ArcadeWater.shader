Shader "Rocket Game/Arcade Water"
{
    Properties
    {
        [MainColor] _BaseColor ("Water tint", Color) = (0.02, 0.25, 0.3, 1)
        _DeepColor ("Deep tint", Color) = (0.01, 0.1, 0.16, 1)
        _FresnelColor ("Fresnel sky tint", Color) = (0.5, 0.66, 0.74, 1)
        _CrestColor ("Crest glint color", Color) = (1, 0.95, 0.88, 1)
        _NormalMap ("Water normal (linear RGB)", 2D) = "bump" {}
        _NormalTiling ("Normal tiling (per metre)", Float) = 0.04
        _NormalStrength ("Normal strength", Range(0, 2)) = 0.8
        _ScrollA ("Normal scroll A", Vector) = (0.007, 0.0035, 0, 0)
        _ScrollB ("Normal scroll B", Vector) = (-0.005, 0.006, 0, 0)
        _SpecPower ("Specular power", Range(8, 512)) = 130
        _SpecStrength ("Specular strength", Range(0, 4)) = 0.8
        _CrestStrength ("Crest strength", Range(0, 2)) = 0.2
        _WaveStrength ("Waves (legacy)", Range(0, 1)) = 0.45
        _GlintFade ("Fade glints with distance", Range(0, 1)) = 1
        _Lava ("Lava mode (0 water, 1 lava)", Range(0, 1)) = 0
        _EmissionMap ("Lava emission", 2D) = "black" {}
        _EmissionTiling ("Emission tiling (per metre)", Float) = 0.02
        _EmissionStrength ("Emission strength", Float) = 2.4
        _EmissionScroll ("Emission scroll", Vector) = (0.004, 0.002, 0, 0)
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Pass
        {
            Name "ArcadeWater"
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex Vertex
            #pragma fragment Fragment
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
                half4 _DeepColor;
                half4 _FresnelColor;
                half4 _CrestColor;
                float4 _ScrollA;
                float4 _ScrollB;
                float4 _EmissionScroll;
                float _NormalTiling;
                float _NormalStrength;
                float _SpecPower;
                float _SpecStrength;
                float _CrestStrength;
                float _WaveStrength;
                float _GlintFade;
                float _Lava;
                float _EmissionTiling;
                float _EmissionStrength;
            CBUFFER_END

            TEXTURE2D(_NormalMap); SAMPLER(sampler_NormalMap);
            TEXTURE2D(_EmissionMap); SAMPLER(sampler_EmissionMap);

            struct Attributes { float3 positionOS : POSITION; };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 world : TEXCOORD0;
                float fogDepth : TEXCOORD1;
            };

            Varyings Vertex(Attributes input)
            {
                Varyings output;
                output.world = TransformObjectToWorld(input.positionOS);
                output.positionCS = TransformWorldToHClip(output.world);
                output.fogDepth = -TransformWorldToView(output.world).z - _ProjectionParams.y;
                return output;
            }

            half4 Fragment(Varyings input) : SV_Target
            {
                float2 xz = input.world.xz;
                float3 toCamera = _WorldSpaceCameraPos - input.world;
                float distanceSq = dot(toCamera.xz, toCamera.xz);
                half detailFade = 1.0 - _GlintFade * smoothstep(4900.0, 360000.0, distanceSq);
                float time = _Time.y;

                // Two scrolling layers of the tileable water normal keep the surface moving without obvious tiling.
                float2 uvA = xz * _NormalTiling + time * _ScrollA.xy;
                float2 uvB = xz * (_NormalTiling * 1.73) + time * _ScrollB.xy;
                half3 nA = SAMPLE_TEXTURE2D(_NormalMap, sampler_NormalMap, uvA).rgb * 2.0 - 1.0;
                half3 nB = SAMPLE_TEXTURE2D(_NormalMap, sampler_NormalMap, uvB).rgb * 2.0 - 1.0;
                half3 n = normalize(half3((nA.xy + nB.xy * 0.82) * _NormalStrength, 1.0));

                float3 viewDir = normalize(toCamera);
                half ndv = saturate(dot(n, viewDir));
                half fresnel = pow(1.0 - ndv, 3.0);

                // Large, cheap macro variation breaks up the repeat at gameplay distance.
                half macro = 0.5 + 0.5 * sin(xz.x * 0.043 + sin(xz.y * 0.031) * 1.7 + time * 0.07)
                    * cos(xz.y * 0.037 - time * 0.05);
                Light mainLight = GetMainLight();
                half3 lightDir = normalize(mainLight.direction);
                half3 halfDir = normalize(lightDir + viewDir);
                half ndh = saturate(dot(n, halfDir));

                half3 color;
                if (_Lava > 0.5)
                {
                    float2 emA_uv = xz * _EmissionTiling + time * _EmissionScroll.xy;
                    float2 emB_uv = xz * (_EmissionTiling * 1.87) - time * _EmissionScroll.yx * 0.8;
                    half3 emA = SAMPLE_TEXTURE2D(_EmissionMap, sampler_EmissionMap, emA_uv).rgb;
                    half3 emB = SAMPLE_TEXTURE2D(_EmissionMap, sampler_EmissionMap, emB_uv).rgb;
                    half3 lava = max(emA, emB * 0.72) + emA * emB * 0.9;
                    half pulse = 0.9 + 0.1 * sin(time * 0.9 + xz.x * 0.08 + xz.y * 0.06);

                    color = _BaseColor.rgb * (0.7 + 0.45 * macro);
                    color = lerp(color, _DeepColor.rgb, saturate(fresnel * 0.45));
                    color += _CrestColor.rgb * lava * 0.3 * _CrestStrength;
                    color += lava * _EmissionStrength * pulse;

                    half spec = pow(ndh, _SpecPower) * _SpecStrength * detailFade;
                    color += mainLight.color * spec * 0.4;
                }
                else
                {
                    color = lerp(_BaseColor.rgb * (0.78 + 0.42 * macro), _DeepColor.rgb, saturate(fresnel * 0.6 + 0.08));
                    color += _FresnelColor.rgb * fresnel * 0.6;

                    // Soft foam-like crest streaks driven by the wave slopes plus a broad sun sheen.
                    half slope = nA.x * 0.55 + nA.y * 0.25 + nB.x * 0.25 + nB.y * 0.55;
                    half crest = smoothstep(0.08, 0.42, slope * 0.55 + (macro - 0.5) * 0.35) * detailFade;
                    color += _CrestColor.rgb * crest * _CrestStrength;

                    half spec = pow(ndh, _SpecPower) * _SpecStrength * detailFade;
                    half sheen = pow(ndh, 14.0) * 0.14 * _SpecStrength;
                    color += mainLight.color * (spec * 1.5 + sheen);
                    color += _FresnelColor.rgb * pow(1.0 - ndv, 1.5) * 0.16;
                }
                return half4(MixFog(color, ComputeFogFactorZ0ToFar(input.fogDepth)), 1);
            }
            ENDHLSL
        }
    }
}
