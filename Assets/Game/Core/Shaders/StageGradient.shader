Shader "Rocket Game/Stage Gradient"
{
    Properties
    {
        _Horizon ("Horizon", Color) = (.93, .76, .61, 1)
        _MidColor ("Mid sky", Color) = (.42, .58, .68, 1)
        _Zenith ("Zenith", Color) = (.24, .51, .67, 1)
        _SunColor ("Sun color", Color) = (1, .92, .78, 1)
        _SunDirection ("Direction to sun (xyz)", Vector) = (0.35, 0.42, -0.55, 0)
        _SunSize ("Sun angular size", Range(0.001, 0.25)) = 0.045
        _SunHalo ("Sun halo", Range(0, 2)) = 0.55
        _CloudTex ("Cloud noise (R body, G detail, B wisps)", 2D) = "black" {}
        _CloudTiling ("Cloud tiling", Float) = 0.55
        _CloudSpeed ("Cloud scroll", Vector) = (0.006, 0.002, 0, 0)
        _CloudColor ("Cloud lit color", Color) = (1, .96, .9, 1)
        _CloudOpacity ("Cloud opacity", Range(0, 1)) = 0.55
        _CloudCoverage ("Cloud coverage", Range(0, 1)) = 0.45
        _HazeColor ("Horizon haze color", Color) = (1, .85, .72, 1)
        _HazeStrength ("Horizon haze strength", Range(0, 2)) = 0.35
    }
    SubShader
    {
        Tags { "Queue"="Background" "RenderType"="Background" "PreviewType"="Skybox" "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Cull Off ZWrite Off
            HLSLPROGRAM
            #pragma vertex Vertex
            #pragma fragment Fragment
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _Horizon;
                half4 _MidColor;
                half4 _Zenith;
                half4 _SunColor;
                float4 _SunDirection;
                float4 _CloudSpeed;
                half4 _CloudColor;
                half4 _HazeColor;
                float _SunSize;
                float _SunHalo;
                float _CloudTiling;
                float _CloudOpacity;
                float _CloudCoverage;
                float _HazeStrength;
            CBUFFER_END

            TEXTURE2D(_CloudTex); SAMPLER(sampler_CloudTex);

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 direction : TEXCOORD0;
            };

            Varyings Vertex(float3 position : POSITION)
            {
                Varyings output;
                output.positionCS = TransformObjectToHClip(position);
                output.direction = position;
                return output;
            }

            half4 Fragment(Varyings input) : SV_Target
            {
                float3 dir = normalize(input.direction);
                float y = dir.y;

                // Three-stop sky: horizon -> mid -> zenith.
                half lower = smoothstep(-0.035, 0.105, y);
                half upper = smoothstep(0.045, 0.40, y);
                half3 color = lerp(_Horizon.rgb, _MidColor.rgb, lower);
                color = lerp(color, _Zenith.rgb, upper);

                // Soft luminous band sitting on the horizon.
                half band = exp(-abs(y) * 24.0);
                color += _HazeColor.rgb * band * _HazeStrength * 0.8;

                // Sun disc + halo from the authored light direction.
                float3 sunDir = normalize(_SunDirection.xyz + float3(0.0001, 0.0001, 0.0001));
                half sdot = saturate(dot(dir, sunDir));
                half disc = smoothstep(cos(_SunSize), cos(_SunSize * 0.72), sdot);
                half halo = pow(sdot, 42.0) * _SunHalo + pow(sdot, 6.0) * _SunHalo * 0.15;
                color += _SunColor.rgb * (disc * 1.6 + halo);

                // Layered drifting cloud deck (projected onto a virtual plane above the horizon).
                float denom = max(y + 0.16, 0.06);
                float2 cuv = dir.xz / denom * _CloudTiling + _Time.y * _CloudSpeed.xy;
                half3 cloudA = SAMPLE_TEXTURE2D(_CloudTex, sampler_CloudTex, cuv).rgb;
                half3 cloudB = SAMPLE_TEXTURE2D(_CloudTex, sampler_CloudTex, cuv * 0.53 + _Time.y * _CloudSpeed.yx * 0.5 + 0.37).rgb;
                half cover = saturate(cloudA.r * 0.55 + cloudB.b * 0.28 + cloudB.g * 0.10);
                half cloudMask = smoothstep(1.0 - _CloudCoverage, 1.0 - _CloudCoverage + 0.22, cover);
                half fade = smoothstep(0.02, 0.16, y) * (1.0 - smoothstep(0.55, 0.95, y) * 0.6);
                cloudMask *= fade * _CloudOpacity;

                half3 cloudColor = lerp(_CloudColor.rgb * 0.72, _CloudColor.rgb * 0.98, cloudB.g);
                cloudColor += _SunColor.rgb * pow(sdot, 9.0) * 0.18;
                color = lerp(color, cloudColor, cloudMask);

                return half4(color, 1);
            }
            ENDHLSL
        }
    }
}
