"""
재고 조회 웹앱 (클라우드 배포용)
- 무신사, 카시나, 튠, 훕시티, ABC마트
"""

import re
import os
import requests
from urllib.parse import urlparse, parse_qs
from flask import Flask, render_template_string, jsonify, request as flask_request

app = Flask(__name__)

# ── 세션 ──
session = requests.Session()
session.headers.update({
    'User-Agent': ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                   'AppleWebKit/537.36 (KHTML, like Gecko) '
                   'Chrome/131.0.0.0 Safari/537.36'),
    'Accept-Language': 'ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7',
})

# ── 상수 ──
SHOPBY_CLIENTS = {
    'kasina':   '183SVEgDg5nHbILW//3jvg==',
    'hoopcity': '1+CL6YBZeYREuhXzxm3FLA==',
}
TUNE_STOREFRONT_TOKEN = 'fafc2c72f352b1cfcf3bea801ab3c7fd'
TUNE_GRAPHQL_URL = 'https://tuneglobal.myshopify.com/api/2025-10/graphql.json'


# ━━━━━━━━━━━━━━━━━━━━ HTML ━━━━━━━━━━━━━━━━━━━━

HTML_TEMPLATE = '''<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no, viewport-fit=cover">
    <meta name="apple-mobile-web-app-capable" content="yes">
    <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
    <meta name="apple-mobile-web-app-title" content="재고조회">
    <title>재고 조회</title>
    <style>
        :root {
            --bg: #0a0a0a; --card: #1c1c1e; --card2: #2c2c2e;
            --text: #f5f5f7; --text2: #8e8e93; --accent: #0a84ff;
            --green: #30d158; --red: #ff453a; --orange: #ff9f0a;
            --border: #38383a;
        }
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            background: var(--bg); color: var(--text);
            min-height: 100vh;
            padding: env(safe-area-inset-top, 0) 0 env(safe-area-inset-bottom, 0);
            -webkit-user-select: none; user-select: none;
        }
        .header { padding: 16px 20px 12px; text-align: center; border-bottom: 1px solid var(--border); }
        .header h1 { font-size: 20px; font-weight: 700; }
        .search-area { padding: 16px 16px 8px; }
        .search-box { display: flex; gap: 8px; }
        .search-box input {
            flex: 1; padding: 12px 16px; background: var(--card);
            border: 1px solid var(--border); border-radius: 12px;
            color: var(--text); font-size: 15px; outline: none; -webkit-appearance: none;
        }
        .search-box input::placeholder { color: var(--text2); }
        .search-box input:focus { border-color: var(--accent); }
        .search-box button {
            padding: 12px 20px; background: var(--accent); color: white;
            border: none; border-radius: 12px; font-size: 15px; font-weight: 600;
            cursor: pointer; white-space: nowrap; -webkit-tap-highlight-color: transparent;
        }
        .search-box button:active { opacity: 0.7; }
        .search-box button:disabled { background: var(--card2); color: var(--text2); }
        .quick-sites {
            display: flex; gap: 8px; padding: 8px 16px 4px;
            overflow-x: auto; -webkit-overflow-scrolling: touch;
        }
        .quick-sites::-webkit-scrollbar { display: none; }
        .site-chip {
            padding: 6px 14px; background: var(--card); border: 1px solid var(--border);
            border-radius: 20px; font-size: 12px; color: var(--text2);
            white-space: nowrap; flex-shrink: 0;
        }
        .loading { display: none; text-align: center; padding: 40px 20px; }
        .loading.active { display: block; }
        .spinner {
            width: 32px; height: 32px; border: 3px solid var(--card2);
            border-top-color: var(--accent); border-radius: 50%;
            animation: spin 0.8s linear infinite; margin: 0 auto 12px;
        }
        @keyframes spin { to { transform: rotate(360deg); } }
        .loading-text { color: var(--text2); font-size: 14px; }
        .result { display: none; padding: 0 16px 100px; }
        .result.active { display: block; }
        .product-card {
            background: var(--card); border-radius: 16px; padding: 16px; margin-bottom: 12px;
        }
        .product-site {
            display: inline-block; padding: 3px 10px; background: var(--accent);
            border-radius: 8px; font-size: 11px; font-weight: 600; margin-bottom: 8px;
        }
        .product-name { font-size: 16px; font-weight: 600; line-height: 1.4; margin-bottom: 8px; }
        .product-meta { display: flex; justify-content: space-between; align-items: center; }
        .product-brand { color: var(--text2); font-size: 13px; }
        .product-price { font-size: 18px; font-weight: 700; color: var(--green); }
        .summary-bar { display: flex; gap: 8px; margin-bottom: 12px; }
        .summary-item {
            flex: 1; background: var(--card); border-radius: 12px;
            padding: 12px 8px; text-align: center;
        }
        .summary-value { font-size: 22px; font-weight: 700; }
        .summary-label { font-size: 11px; color: var(--text2); margin-top: 2px; }
        .size-list-header {
            display: flex; padding: 10px 16px; font-size: 12px;
            color: var(--text2); font-weight: 600; border-bottom: 1px solid var(--border);
        }
        .size-list-header span:nth-child(1) { flex: 1; }
        .size-list-header span:nth-child(2) { width: 80px; text-align: center; }
        .size-list-header span:nth-child(3) { width: 70px; text-align: right; }
        .size-card { background: var(--card); border-radius: 12px; overflow: hidden; }
        .size-row {
            display: flex; align-items: center; padding: 14px 16px;
            border-bottom: 1px solid var(--border);
        }
        .size-row:last-child { border-bottom: none; }
        .size-row.soldout { opacity: 0.45; }
        .size-name { flex: 1; font-size: 15px; font-weight: 500; }
        .size-qty { width: 80px; text-align: center; font-size: 15px; font-weight: 600; }
        .size-status {
            width: 70px; text-align: right; font-size: 12px; font-weight: 600;
            padding: 4px 10px; border-radius: 8px;
        }
        .size-status.in-stock { color: var(--green); background: rgba(48,209,88,0.12); }
        .size-status.out-of-stock { color: var(--red); background: rgba(255,69,58,0.12); }
        .error { display: none; text-align: center; padding: 40px 20px; }
        .error.active { display: block; }
        .error-text { color: var(--red); font-size: 15px; }
        .empty-state { text-align: center; padding: 60px 20px; color: var(--text2); }
        .empty-icon { font-size: 48px; margin-bottom: 12px; opacity: 0.5; }
        .empty-text { font-size: 14px; line-height: 1.6; }
    </style>
</head>
<body>
    <div class="header"><h1>재고 조회</h1></div>
    <div class="search-area">
        <div class="search-box">
            <input type="url" id="urlInput" placeholder="상품 URL 입력"
                   autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false">
            <button id="checkBtn" onclick="checkStock()">조회</button>
        </div>
    </div>
    <div class="quick-sites">
        <span class="site-chip">무신사</span>
        <span class="site-chip">카시나</span>
        <span class="site-chip">튠</span>
        <span class="site-chip">훕시티</span>
        <span class="site-chip">ABC마트</span>
    </div>
    <div class="empty-state" id="emptyState">
        <div class="empty-icon">📦</div>
        <div class="empty-text">상품 URL을 입력하면<br>사이즈별 재고를 확인합니다</div>
    </div>
    <div class="loading" id="loading">
        <div class="spinner"></div>
        <div class="loading-text">재고 확인 중...</div>
    </div>
    <div class="error" id="error">
        <div class="error-text" id="errorText"></div>
    </div>
    <div class="result" id="result">
        <div class="product-card">
            <span class="product-site" id="productSite"></span>
            <div class="product-name" id="productName"></div>
            <div class="product-meta">
                <span class="product-brand" id="productBrand"></span>
                <span class="product-price" id="productPrice"></span>
            </div>
        </div>
        <div class="summary-bar">
            <div class="summary-item">
                <div class="summary-value" id="totalSizes">0</div>
                <div class="summary-label">전체</div>
            </div>
            <div class="summary-item">
                <div class="summary-value" style="color:var(--green)" id="inStockCount">0</div>
                <div class="summary-label">재고있음</div>
            </div>
            <div class="summary-item">
                <div class="summary-value" style="color:var(--red)" id="soldoutCount">0</div>
                <div class="summary-label">품절</div>
            </div>
            <div class="summary-item">
                <div class="summary-value" style="color:var(--orange)" id="totalQty">0</div>
                <div class="summary-label">총 재고</div>
            </div>
        </div>
        <div class="size-list-header">
            <span>사이즈</span><span>수량</span><span>상태</span>
        </div>
        <div class="size-card" id="sizeList"></div>
    </div>
    <script>
        const urlInput = document.getElementById('urlInput');
        const checkBtn = document.getElementById('checkBtn');
        urlInput.addEventListener('keydown', e => { if (e.key === 'Enter') checkStock(); });

        async function checkStock() {
            const url = urlInput.value.trim();
            if (!url) return;
            showState('loading');
            checkBtn.disabled = true;
            try {
                const resp = await fetch('/api/check', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({url}),
                });
                const data = await resp.json();
                if (!resp.ok) { showError(data.error || '오류 발생'); return; }
                displayResult(data);
            } catch (err) { showError('서버 연결 실패'); }
            finally { checkBtn.disabled = false; }
        }

        function showState(state) {
            ['emptyState','loading','error','result'].forEach(id => {
                const el = document.getElementById(id);
                el.classList.remove('active');
                if (id === 'emptyState') el.style.display = 'none';
            });
            if (state) document.getElementById(state).classList.add('active');
        }

        function showError(msg) {
            showState('error');
            document.getElementById('errorText').textContent = msg;
        }

        function displayResult(data) {
            showState('result');
            document.getElementById('productSite').textContent = data.site || '';
            document.getElementById('productName').textContent = data.name || '';
            document.getElementById('productBrand').textContent = data.brand || '';
            const price = data.price;
            document.getElementById('productPrice').textContent =
                price != null ? Number(price).toLocaleString() + '원' : '';

            const sizes = data.sizes || [];
            let inStock = 0, soldout = 0, totalQty = 0, hasQty = false;
            const sizeList = document.getElementById('sizeList');
            sizeList.innerHTML = '';

            sizes.forEach(s => {
                if (s.available) inStock++; else soldout++;
                if (s.qty != null) { hasQty = true; totalQty += s.qty; }
                const row = document.createElement('div');
                row.className = 'size-row' + (s.available ? '' : ' soldout');
                row.innerHTML = `
                    <span class="size-name">${s.size}</span>
                    <span class="size-qty">${s.qty != null ? s.qty.toLocaleString() : '비공개'}</span>
                    <span class="size-status ${s.available ? 'in-stock' : 'out-of-stock'}">${s.available ? '재고있음' : '품절'}</span>
                `;
                sizeList.appendChild(row);
            });

            document.getElementById('totalSizes').textContent = sizes.length;
            document.getElementById('inStockCount').textContent = inStock;
            document.getElementById('soldoutCount').textContent = soldout;
            document.getElementById('totalQty').textContent = hasQty ? totalQty.toLocaleString() : '-';
        }
    </script>
</body>
</html>'''


# ━━━━━━━━━━━━━━━━━━━━ 라우트 ━━━━━━━━━━━━━━━━━━━━

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)


@app.route('/api/check', methods=['POST'])
def api_check():
    url = (flask_request.json or {}).get('url', '').strip()
    if not url:
        return jsonify({'error': 'URL을 입력하세요.'}), 400

    site_info = detect_site(url)
    if site_info is None:
        return jsonify({'error': '지원하지 않는 URL입니다.'}), 400

    site, params = site_info
    try:
        handlers = {
            'musinsa': lambda: check_musinsa(params),
            'kasina': lambda: check_shopby('kasina', params),
            'hoopcity': lambda: check_shopby('hoopcity', params),
            'tune': lambda: check_tune(params),
            'abcmart': lambda: check_abcmart(*params),
        }
        result = handlers.get(site, lambda: None)()
        if result:
            return jsonify(result)
        return jsonify({'error': '상품 정보를 가져올 수 없습니다.'}), 404
    except Exception as e:
        return jsonify({'error': f'오류: {e}'}), 500


# ━━━━━━━━━━━━━━━━━━━━ URL 판별 ━━━━━━━━━━━━━━━━━━━━

def detect_site(url):
    try:
        parsed = urlparse(url)
        host = parsed.hostname or ''
        path = parsed.path

        if 'musinsa.com' in host:
            m = re.search(r'/products/(\d+)', path)
            if m: return ('musinsa', m.group(1))
        if 'kasina.co.kr' in host:
            m = re.search(r'/product-detail/(\d+)', path)
            if m: return ('kasina', m.group(1))
        if 'hoopcity.co.kr' in host:
            m = re.search(r'/product-detail/(\d+)', path)
            if m: return ('hoopcity', m.group(1))
        if 'tune.kr' in host:
            m = re.search(r'/products/([^/?#]+)', path)
            if m: return ('tune', m.group(1))
        if 'a-rt.com' in host:
            qs = parse_qs(parsed.query)
            prdt_no = qs.get('prdtNo', [None])[0]
            if prdt_no:
                return ('abcmart', (host.split('.')[0], prdt_no))
    except Exception:
        pass
    return None


# ━━━━━━━━━━━━━━━━━━━━ 무신사 ━━━━━━━━━━━━━━━━━━━━

def check_musinsa(goods_id):
    info = session.get(
        f'https://goods-detail.musinsa.com/api2/goods/{goods_id}', timeout=10
    ).json().get('data') or {}

    name = info.get('goodsNm', '')
    bi = info.get('brand') or info.get('brandInfo') or {}
    brand = bi.get('brandName', '') if isinstance(bi, dict) else str(bi)
    pi = info.get('goodsPrice') or {}
    price = pi.get('salePrice') or pi.get('normalPrice')
    is_out = info.get('isOutOfStock', False)
    sale_type = info.get('goodsSaleType', '')

    opt_data = session.get(
        f'https://goods-detail.musinsa.com/api2/goods/{goods_id}/options', timeout=10
    ).json().get('data') or {}

    size_list = []
    for item in (opt_data.get('optionItems') or []):
        vals = item.get('optionValues') or []
        size_list.append({
            'no': item['no'],
            'size': vals[0]['name'] if vals else item.get('managedCode', '?'),
        })

    if is_out or sale_type in ('STOP_SALE', 'SOLDOUT', 'MANUAL_SOLDOUT'):
        return {'site': '무신사', 'name': name, 'brand': brand, 'price': price,
                'sizes': [{'size': s['size'], 'qty': 0, 'available': False} for s in size_list]}

    sizes = []
    for s in size_list:
        qty = musinsa_binary_stock(goods_id, s['no'])
        sizes.append({'size': s['size'], 'qty': qty, 'available': qty > 0})
    return {'site': '무신사', 'name': name, 'brand': brand, 'price': price, 'sizes': sizes}


def musinsa_binary_stock(goods_id, option_no, max_qty=500):
    url = f'https://goods-detail.musinsa.com/api2/goods/{goods_id}/options/check-available-stock'

    active_fid = None
    for fid in (1, 2):
        try:
            r = session.post(url, json={
                'fulfillmentCenterId': fid, 'optionItemNo': option_no, 'quantity': 1}, timeout=5)
            if r.ok and not r.json().get('data', {}).get('isOutOfStock', True):
                active_fid = fid
                break
        except Exception:
            continue
    if active_fid is None:
        return 0

    try:
        r = session.post(url, json={
            'fulfillmentCenterId': active_fid, 'optionItemNo': option_no, 'quantity': max_qty}, timeout=10)
        if r.ok and not r.json().get('data', {}).get('isOutOfStock', True):
            return max_qty
    except Exception:
        return -1

    low, high, result = 1, max_qty, 0
    while low <= high:
        mid = (low + high) // 2
        try:
            r = session.post(url, json={
                'fulfillmentCenterId': active_fid, 'optionItemNo': option_no, 'quantity': mid}, timeout=10)
            if r.ok:
                if r.json().get('data', {}).get('isOutOfStock', True):
                    high = mid - 1
                else:
                    result = mid
                    low = mid + 1
            else:
                high = mid - 1
        except Exception:
            high = mid - 1
    return result


# ━━━━━━━━━━━━━━━━━━━━ 카시나 / 훕시티 ━━━━━━━━━━━━━━━━━━━━

def check_shopby(site, product_no):
    site_label = {'kasina': '카시나', 'hoopcity': '훕시티'}.get(site, site)
    headers = {
        'clientid': SHOPBY_CLIENTS[site], 'platform': 'PC', 'version': '1.0',
        'Accept': 'application/json', 'Content-Type': 'application/json',
    }

    resp = session.get(
        f'https://shop-api.e-ncp.com/products/{product_no}?channelType=&preview=false',
        headers=headers, timeout=10)
    if resp.status_code != 200:
        return None
    info = resp.json()

    name = info.get('baseInfo', {}).get('productName', '')
    bi = info.get('brand') or {}
    brand = bi.get('name', '') if isinstance(bi, dict) else ''
    pi = info.get('price') or {}
    price = pi.get('salePrice') or pi.get('immediateDiscountedPrice')

    resp2 = session.get(
        f'https://shop-api.e-ncp.com/products/{product_no}/options?preview=false',
        headers=headers, timeout=10)
    if resp2.status_code != 200:
        return None

    option_list = []
    for opt in (resp2.json().get('flatOptions') or []):
        value = opt.get('value', '')
        sale_type = opt.get('saleType', '')
        stock_cnt = opt.get('stockCnt', 0)
        forced = opt.get('forcedSoldOut', False)
        available = (sale_type == 'AVAILABLE') and not forced
        option_list.append({
            'size': value.split('|')[-1].strip(),
            'qty': None if stock_cnt == -999 else stock_cnt,
            'available': available,
            'optionNo': opt.get('optionNo'),
        })

    # 정확한 재고 수량 확인
    avail = [o for o in option_list if o['available'] and o['optionNo']]
    for o in avail:
        # 1차: order-sheets API로 stockCnt 시도
        real_qty = shopby_order_sheet_stock(headers, product_no, o['optionNo'])
        if real_qty is not None:
            o['qty'] = real_qty
        else:
            # 2차: 이진 탐색으로 정확한 수량 확인
            bin_qty = shopby_binary_stock(headers, product_no, o['optionNo'])
            if bin_qty is not None:
                o['qty'] = bin_qty

    return {'site': site_label, 'name': name, 'brand': brand, 'price': price,
            'sizes': [{'size': o['size'], 'qty': o['qty'], 'available': o['available']}
                      for o in option_list]}


def shopby_order_sheet_stock(headers, product_no, option_no):
    try:
        r = session.post('https://shop-api.e-ncp.com/order-sheets', headers=headers, json={
            'products': [{'productNo': int(product_no), 'optionNo': option_no,
                          'orderCnt': 1, 'additionalProducts': []}]}, timeout=10)
        if r.status_code != 200:
            return None
        sheet_no = r.json().get('orderSheetNo')
        if not sheet_no:
            return None

        r2 = session.get(f'https://shop-api.e-ncp.com/order-sheets/{sheet_no}',
                         headers=headers, timeout=10)
        if r2.status_code != 200:
            return None
        data = r2.json()

        for g in (data.get('deliveryGroups') or []):
            for p in (g.get('orderProducts') or []):
                for o in (p.get('orderProductOptions') or []):
                    s = o.get('stockCnt')
                    if s is not None and s != -999:
                        return s
        for p in (data.get('orderSheetProducts') or []):
            for o in (p.get('orderProductOptions') or []):
                s = o.get('stockCnt')
                if s is not None and s != -999:
                    return s
    except Exception:
        pass
    return None


def shopby_binary_stock(headers, product_no, option_no, max_qty=300):
    """ShopBy order-sheets 이진 탐색으로 정확한 재고 수량 확인"""
    def _try_order(cnt):
        try:
            r = session.post('https://shop-api.e-ncp.com/order-sheets', headers=headers, json={
                'products': [{'productNo': int(product_no), 'optionNo': option_no,
                              'orderCnt': cnt, 'additionalProducts': []}]}, timeout=10)
            if r.status_code == 200 and r.json().get('orderSheetNo'):
                return True
            return False
        except Exception:
            return False

    if not _try_order(1):
        return 0
    if _try_order(max_qty):
        return max_qty

    low, high, result = 1, max_qty, 1
    while low <= high:
        mid = (low + high) // 2
        if _try_order(mid):
            result = mid
            low = mid + 1
        else:
            high = mid - 1
    return result


# ━━━━━━━━━━━━━━━━━━━━ 튠 ━━━━━━━━━━━━━━━━━━━━

def check_tune(handle):
    query = '{ product(handle: "%s") { title vendor variants(first:50) { edges { node { title availableForSale quantityAvailable price { amount } selectedOptions { name value } }}}}}' % handle
    headers = {
        'Content-Type': 'application/json', 'Accept': 'application/json',
        'X-Shopify-Storefront-Access-Token': TUNE_STOREFRONT_TOKEN,
    }
    r = session.post(TUNE_GRAPHQL_URL, json={'query': query}, headers=headers, timeout=10)
    if r.status_code != 200:
        return None

    product = (r.json().get('data') or {}).get('product')
    if not product:
        return None

    name = product.get('title', '')
    brand = product.get('vendor', '')
    variants = product.get('variants', {}).get('edges', [])

    price = None
    if variants:
        try:
            price = int(float(variants[0]['node']['price']['amount']))
        except (ValueError, TypeError, KeyError):
            pass

    sizes = []
    for e in variants:
        n = e['node']
        opts = n.get('selectedOptions', [])
        sz = next((o['value'] for o in opts if o.get('name', '').lower() in ('size', '사이즈')), '')
        if not sz:
            sz = n.get('title', '').split('/')[-1].strip()
        sizes.append({'size': sz, 'qty': n.get('quantityAvailable', 0),
                      'available': n.get('availableForSale', False)})

    return {'site': '튠', 'name': name, 'brand': brand, 'price': price, 'sizes': sizes}


# ━━━━━━━━━━━━━━━━━━━━ ABC마트 ━━━━━━━━━━━━━━━━━━━━

def check_abcmart(subdomain, prdt_no):
    site_label = 'ABC마트' if subdomain == 'abcmart' else '그랜드스테이지'
    headers = {
        'X-Requested-With': 'XMLHttpRequest',
        'Accept': 'application/json, text/javascript, */*; q=0.01',
        'Referer': f'https://{subdomain}.a-rt.com/product/new?prdtNo={prdt_no}',
    }
    r = session.get(f'https://{subdomain}.a-rt.com/product/info?prdtNo={prdt_no}',
                    headers=headers, timeout=10)
    if r.status_code != 200:
        return None

    data = r.json()
    name = data.get('prdtName') or data.get('engPrdtName', '')
    bi = data.get('brand') or {}
    brand = (bi.get('brandName') or bi.get('brandEnName', '')) if isinstance(bi, dict) else ''
    pi = data.get('productPrice') or {}
    price = pi.get('sellAmt') or pi.get('normalAmt')

    sizes = []
    for o in (data.get('productOption') or []):
        qty = o.get('orderPsbltQty', 0)
        sizes.append({'size': o.get('optnName', ''), 'qty': qty, 'available': qty > 0})

    return {'site': site_label, 'name': name, 'brand': brand, 'price': price, 'sizes': sizes}


# ━━━━━━━━━━━━━━━━━━━━ 실행 ━━━━━━━━━━━━━━━━━━━━

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
