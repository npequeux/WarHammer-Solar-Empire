Shader "Warhammer/Planet"
{
    Properties
    {
        _MainTex ("Surface", 2D) = "white" {}
        _LightDir ("Star Direction", Vector) = (0.5, 0.7, 0.3, 0)
        _Atmosphere ("Atmosphere", Color) = (0.3, 0.5, 0.9, 1)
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
                float2 uv : TEXCOORD0;
            };
            struct v2f
            {
                float4 pos : SV_POSITION;
                float3 n : TEXCOORD0;
                float2 uv : TEXCOORD1;
                float3 w : TEXCOORD2;
            };
            sampler2D _MainTex;
            float4 _LightDir;
            fixed4 _Atmosphere;

            v2f vert(appdata v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.n = UnityObjectToWorldNormal(v.normal);
                o.uv = v.uv;
                o.w = mul(unity_ObjectToWorld, v.vertex).xyz;
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                float3 N = normalize(i.n);
                float3 V = normalize(_WorldSpaceCameraPos - i.w);
                float ndl = max(dot(N, normalize(_LightDir.xyz)), 0);
                float3 surface = tex2D(_MainTex, i.uv).rgb;
                float3 lit = surface * (0.18 + 0.82 * ndl);
                float rim = pow(1 - max(dot(N, V), 0), 3.2);
                float3 col = lit + _Atmosphere.rgb * rim * (0.35 + 0.65 * ndl);
                return fixed4(col, 1);
            }
            ENDCG
        }
    }
}
