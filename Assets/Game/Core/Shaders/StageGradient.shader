Shader "Rocket Game/Stage Gradient"
{
    Properties
    {
        _Horizon ("Horizon", Color) = (.93, .76, .61, 1)
        _Zenith ("Zenith", Color) = (.24, .51, .67, 1)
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
                half4 _Zenith;
            CBUFFER_END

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
                half blend = smoothstep(-.03h, .38h, normalize(input.direction).y);
                return lerp(_Horizon, _Zenith, blend);
            }
            ENDHLSL
        }
    }
}
