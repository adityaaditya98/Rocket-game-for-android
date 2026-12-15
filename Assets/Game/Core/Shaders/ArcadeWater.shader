Shader "Rocket Game/Arcade Water"
{
    Properties
    {
        [MainColor] _BaseColor ("Water tint", Color) = (0.03, 0.48, 0.55, 1)
        _WaveStrength ("Waves", Range(0, 1)) = 0.45
        _GlintFade ("Fade glints with distance", Range(0, 1)) = 0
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
            #pragma shader_feature_local_fragment _LAVA_SEAMS
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
                half _WaveStrength;
                half _GlintFade;
            CBUFFER_END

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
                float2 waveCoord = input.world.xz * float2(0.15, 0.22);
                float2 tile = floor(waveCoord);
                float2 uv = frac(waveCoord);
                float split = step(uv.x, uv.y);
                float hash = frac(dot(tile + split, float2(0.2187, 0.3719)));
                half wave = sin(dot(input.world.xz, float2(0.055, 0.24)) + hash * 1.9 - _Time.y * 2.1);
                half glint = smoothstep(0.77, 0.99, wave) * smoothstep(0.49, 0.78, hash);
                float2 fromCamera = input.world.xz - _WorldSpaceCameraPos.xz;
                half nearDetail = 1 - _GlintFade * smoothstep(2500.0, 32400.0, dot(fromCamera, fromCamera));
                #if defined(_LAVA_SEAMS)
                    float stagger = floor(waveCoord.y) * .38 + uv.y * .52;
                    float seamX = abs(frac(waveCoord.x * .63 + stagger) - .5);
                    float seamY = abs(uv.y - .5);
                    half seams = (1 - smoothstep(.018, .085, min(seamX, seamY))) * smoothstep(.14, .7, hash);
                    half3 color = _BaseColor.rgb * (.93h + .14h * hash);
                    color += seams * nearDetail * (.70h + wave * .12h) * half3(.66h, .26h, .065h);
                #else
                    half3 color = _BaseColor.rgb * (1 + (hash * .25h - .10h) * nearDetail);
                    color += glint * nearDetail * _WaveStrength * half3(.33h, .40h, .43h);
                #endif
                return half4(MixFog(color, ComputeFogFactorZ0ToFar(input.fogDepth)), 1);
            }
            ENDHLSL
        }
    }
}
