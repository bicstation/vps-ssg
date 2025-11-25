# /var/www/api.bic-saving.com/app/data/serializers.py

from rest_framework import serializers
# modelsはapp/data直下にあるため、相対インポートでOK
# MerchantSource, Maker をインポート
from .models import Product, PrimaryCategory, Maker, MerchantSource 

# ==============================================================================
# 1. MakerSerializer (メーカーリストAPI用) 🏭
# ==============================================================================
class MakerSerializer(serializers.ModelSerializer):
    """
    メーカー名とスラッグ、および商品件数を提供する Serializer
    """
    class Meta:
        model = Maker
        fields = ['name', 'slug', 'product_count']


# ==============================================================================
# 2. MerchantSourceSerializer (新規追加: MID解決API用) 🔗
# ==============================================================================
class MerchantSourceSerializer(serializers.ModelSerializer):
    """
    ドメイン名からMIDを取得するための Serializer
    """
    class Meta:
        model = MerchantSource
        # フロントエンドがリンク生成に必要な最小限のフィールド
        fields = ('merchant_id', 'merchant_name', 'domain_name') 


# ==============================================================================
# 3. ProductSerializer (既存の商品一覧API用) 🔎
# ==============================================================================
class ProductSerializer(serializers.ModelSerializer):
    # ★修正点: source='maker.slug' を SerializerMethodField に変更し、Noneを安全に処理する★
    maker_slug = serializers.SerializerMethodField()
    maker_name = serializers.SerializerMethodField() # maker_nameも同様にNull処理が必要

    class Meta:
        model = Product
        fields = [
            'id', 
            'product_name', 
            'price', 
            'original_price',
            'image_url', 
            'description',
            'final_category_id', 
            'product_url',   # ★追加フィールド
            'domain_name',   # ★追加フィールド
            'maker_slug',    # ★追加フィールド
            'maker_name',    # ★追加フィールド
        ]
    
    # Makerのslugを取得するカスタムメソッド (obj.makerがNoneの場合に備える)
    def get_maker_slug(self, obj):
        """makerがNoneの場合は空文字列を返す"""
        return obj.maker.slug if obj.maker else ""

    # Makerのnameを取得するカスタムメソッド (obj.makerがNoneの場合に備える)
    def get_maker_name(self, obj):
        """makerがNoneの場合は空文字列を返す"""
        return obj.maker.name if obj.maker else ""


# ==============================================================================
# 4. CategorySerializer (階層型カテゴリAPI用) 📁
# ==============================================================================
class CategorySerializer(serializers.ModelSerializer):
    """
    再帰的な子カテゴリを含む PrimaryCategory 用 Serializer
    """
    children = serializers.SerializerMethodField()

    class Meta:
        model = PrimaryCategory
        # children を含む、必要なフィールドをリストアップ
        fields = ('id', 'name', 'product_count', 'children')

    # children フィールドのデータを取得するためのカスタムメソッド
    def get_children(self, obj):
        """
        子カテゴリを取得し、CategorySerializer（自分自身）を使って再帰的にシリアライズする
        """
        # obj.children.all() は PrimaryCategory モデルの related_name='children' に対応
        # 順番をID順でソート
        children = obj.children.all().order_by('id') 
        
        # 'self' を使った再帰呼び出し
        return CategorySerializer(children, many=True).data