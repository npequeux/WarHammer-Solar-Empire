Shader "Warhammer/Atmosphere"
{
    Properties { _Color ("Glow", Color) = (0.3,0.5,1,1) }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent" }
        Blend SrcAlpha One
        ZWrite Off
        Cull Back
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            struct appdata { float4 vertex:POSITION; float3 normal:NORMAL; };
            struct v2f { float4 pos:SV_POSITION; float3 n:TEXCOORD0; float3 w:TEXCOORD1; };
            fixed4 _Color;
            v2f vert(appdata v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.n = UnityObjectToWorldNormal(v.normal);
                o.w = mul(unity_ObjectToWorld, v.vertex).xyz;
                return o;
            }
            fixed4 frag(v2f i) : SV_Target
            {
                float3 N = normalize(i.n);
                float3 V = normalize(_WorldSpaceCameraPos - i.w);
                float rim = pow(1 - max(dot(N, V), 0), 2.4);
                return fixed4(_Color.rgb * rim, rim * _Color.a);
            }
            ENDCG
        }
    }
}
