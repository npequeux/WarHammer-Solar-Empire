Shader "Warhammer/Ship"
{
    Properties
    {
        _Tint ("Faction Tint", Color) = (1,1,1,1)
        _Emission ("Emissive", Range(0,1)) = 0.18
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" }
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"

            struct appdata
            {
                float4 vertex : POSITION;
                float3 normal : NORMAL;
                float4 color : COLOR;
            };
            struct v2f
            {
                float4 pos : SV_POSITION;
                float3 n : TEXCOORD0;
                float3 w : TEXCOORD1;
                float4 col : TEXCOORD2;
            };
            fixed4 _Tint;
            float _Emission;

            v2f vert(appdata v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.n = UnityObjectToWorldNormal(v.normal);
                o.w = mul(unity_ObjectToWorld, v.vertex).xyz;
                o.col = v.color;
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                float3 base = lerp(i.col.rgb, i.col.rgb * _Tint.rgb * 1.6, i.col.a);
                float3 N = normalize(i.n);
                float3 L = normalize(_WorldSpaceLightPos0.xyz);
                float3 V = normalize(_WorldSpaceCameraPos - i.w);
                float diff = max(dot(N, L), 0) * 0.6 + 0.4;
                float spec = pow(max(dot(reflect(-L, N), V), 0), 26) * 0.35;
                float rim = pow(1 - max(dot(N, V), 0), 3) * 0.3;
                float3 col = base * diff + spec + rim * _Tint.rgb + base * _Emission;
                return fixed4(col, 1);
            }
            ENDCG
        }
    }
}
