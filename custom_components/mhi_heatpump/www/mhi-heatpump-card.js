// node_modules/@lit/reactive-element/css-tag.js
var e = globalThis, t = e.ShadowRoot && (e.ShadyCSS === void 0 || e.ShadyCSS.nativeShadow) && "adoptedStyleSheets" in Document.prototype && "replace" in CSSStyleSheet.prototype, n = Symbol(), r = /* @__PURE__ */ new WeakMap(), i = class {
	constructor(e, t, r) {
		if (this._$cssResult$ = !0, r !== n) throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");
		this.cssText = e, this.t = t;
	}
	get styleSheet() {
		let e = this.o, n = this.t;
		if (t && e === void 0) {
			let t = n !== void 0 && n.length === 1;
			t && (e = r.get(n)), e === void 0 && ((this.o = e = new CSSStyleSheet()).replaceSync(this.cssText), t && r.set(n, e));
		}
		return e;
	}
	toString() {
		return this.cssText;
	}
}, a = (e) => new i(typeof e == "string" ? e : e + "", void 0, n), o = (e, ...t) => new i(e.length === 1 ? e[0] : t.reduce((t, n, r) => t + ((e) => {
	if (!0 === e._$cssResult$) return e.cssText;
	if (typeof e == "number") return e;
	throw Error("Value passed to 'css' function must be a 'css' function result: " + e + ". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.");
})(n) + e[r + 1], e[0]), e, n), s = (n, r) => {
	if (t) n.adoptedStyleSheets = r.map((e) => e instanceof CSSStyleSheet ? e : e.styleSheet);
	else for (let t of r) {
		let r = document.createElement("style"), i = e.litNonce;
		i !== void 0 && r.setAttribute("nonce", i), r.textContent = t.cssText, n.appendChild(r);
	}
}, c = t ? (e) => e : (e) => e instanceof CSSStyleSheet ? ((e) => {
	let t = "";
	for (let n of e.cssRules) t += n.cssText;
	return a(t);
})(e) : e, { is: l, defineProperty: u, getOwnPropertyDescriptor: d, getOwnPropertyNames: f, getOwnPropertySymbols: p, getPrototypeOf: ee } = Object, m = globalThis, h = m.trustedTypes, g = h ? h.emptyScript : "", _ = m.reactiveElementPolyfillSupport, v = (e, t) => e, y = {
	toAttribute(e, t) {
		switch (t) {
			case Boolean:
				e = e ? g : null;
				break;
			case Object:
			case Array: e = e == null ? e : JSON.stringify(e);
		}
		return e;
	},
	fromAttribute(e, t) {
		let n = e;
		switch (t) {
			case Boolean:
				n = e !== null;
				break;
			case Number:
				n = e === null ? null : Number(e);
				break;
			case Object:
			case Array: try {
				n = JSON.parse(e);
			} catch {
				n = null;
			}
		}
		return n;
	}
}, b = (e, t) => !l(e, t), x = {
	attribute: !0,
	type: String,
	converter: y,
	reflect: !1,
	useDefault: !1,
	hasChanged: b
};
Symbol.metadata ??= Symbol("metadata"), m.litPropertyMetadata ??= /* @__PURE__ */ new WeakMap();
var S = class extends HTMLElement {
	static addInitializer(e) {
		this._$Ei(), (this.l ??= []).push(e);
	}
	static get observedAttributes() {
		return this.finalize(), this._$Eh && [...this._$Eh.keys()];
	}
	static createProperty(e, t = x) {
		if (t.state && (t.attribute = !1), this._$Ei(), this.prototype.hasOwnProperty(e) && ((t = Object.create(t)).wrapped = !0), this.elementProperties.set(e, t), !t.noAccessor) {
			let n = Symbol(), r = this.getPropertyDescriptor(e, n, t);
			r !== void 0 && u(this.prototype, e, r);
		}
	}
	static getPropertyDescriptor(e, t, n) {
		let { get: r, set: i } = d(this.prototype, e) ?? {
			get() {
				return this[t];
			},
			set(e) {
				this[t] = e;
			}
		};
		return {
			get: r,
			set(t) {
				let a = r?.call(this);
				i?.call(this, t), this.requestUpdate(e, a, n);
			},
			configurable: !0,
			enumerable: !0
		};
	}
	static getPropertyOptions(e) {
		return this.elementProperties.get(e) ?? x;
	}
	static _$Ei() {
		if (this.hasOwnProperty(v("elementProperties"))) return;
		let e = ee(this);
		e.finalize(), e.l !== void 0 && (this.l = [...e.l]), this.elementProperties = new Map(e.elementProperties);
	}
	static finalize() {
		if (this.hasOwnProperty(v("finalized"))) return;
		if (this.finalized = !0, this._$Ei(), this.hasOwnProperty(v("properties"))) {
			let e = this.properties, t = [...f(e), ...p(e)];
			for (let n of t) this.createProperty(n, e[n]);
		}
		let e = this[Symbol.metadata];
		if (e !== null) {
			let t = litPropertyMetadata.get(e);
			if (t !== void 0) for (let [e, n] of t) this.elementProperties.set(e, n);
		}
		this._$Eh = /* @__PURE__ */ new Map();
		for (let [e, t] of this.elementProperties) {
			let n = this._$Eu(e, t);
			n !== void 0 && this._$Eh.set(n, e);
		}
		this.elementStyles = this.finalizeStyles(this.styles);
	}
	static finalizeStyles(e) {
		let t = [];
		if (Array.isArray(e)) {
			let n = new Set(e.flat(1 / 0).reverse());
			for (let e of n) t.unshift(c(e));
		} else e !== void 0 && t.push(c(e));
		return t;
	}
	static _$Eu(e, t) {
		let n = t.attribute;
		return !1 === n ? void 0 : typeof n == "string" ? n : typeof e == "string" ? e.toLowerCase() : void 0;
	}
	constructor() {
		super(), this._$Ep = void 0, this.isUpdatePending = !1, this.hasUpdated = !1, this._$Em = null, this._$Ev();
	}
	_$Ev() {
		this._$ES = new Promise((e) => this.enableUpdating = e), this._$AL = /* @__PURE__ */ new Map(), this._$E_(), this.requestUpdate(), this.constructor.l?.forEach((e) => e(this));
	}
	addController(e) {
		(this._$EO ??= /* @__PURE__ */ new Set()).add(e), this.renderRoot !== void 0 && this.isConnected && e.hostConnected?.();
	}
	removeController(e) {
		this._$EO?.delete(e);
	}
	_$E_() {
		let e = /* @__PURE__ */ new Map(), t = this.constructor.elementProperties;
		for (let n of t.keys()) this.hasOwnProperty(n) && (e.set(n, this[n]), delete this[n]);
		e.size > 0 && (this._$Ep = e);
	}
	createRenderRoot() {
		let e = this.shadowRoot ?? this.attachShadow(this.constructor.shadowRootOptions);
		return s(e, this.constructor.elementStyles), e;
	}
	connectedCallback() {
		this.renderRoot ??= this.createRenderRoot(), this.enableUpdating(!0), this._$EO?.forEach((e) => e.hostConnected?.());
	}
	enableUpdating(e) {}
	disconnectedCallback() {
		this._$EO?.forEach((e) => e.hostDisconnected?.());
	}
	attributeChangedCallback(e, t, n) {
		this._$AK(e, n);
	}
	_$ET(e, t) {
		let n = this.constructor.elementProperties.get(e), r = this.constructor._$Eu(e, n);
		if (r !== void 0 && !0 === n.reflect) {
			let i = (n.converter?.toAttribute === void 0 ? y : n.converter).toAttribute(t, n.type);
			this._$Em = e, i == null ? this.removeAttribute(r) : this.setAttribute(r, i), this._$Em = null;
		}
	}
	_$AK(e, t) {
		let n = this.constructor, r = n._$Eh.get(e);
		if (r !== void 0 && this._$Em !== r) {
			let e = n.getPropertyOptions(r), i = typeof e.converter == "function" ? { fromAttribute: e.converter } : e.converter?.fromAttribute === void 0 ? y : e.converter;
			this._$Em = r;
			let a = i.fromAttribute(t, e.type);
			this[r] = a ?? this._$Ej?.get(r) ?? a, this._$Em = null;
		}
	}
	requestUpdate(e, t, n, r = !1, i) {
		if (e !== void 0) {
			let a = this.constructor;
			if (!1 === r && (i = this[e]), n ??= a.getPropertyOptions(e), !((n.hasChanged ?? b)(i, t) || n.useDefault && n.reflect && i === this._$Ej?.get(e) && !this.hasAttribute(a._$Eu(e, n)))) return;
			this.C(e, t, n);
		}
		!1 === this.isUpdatePending && (this._$ES = this._$EP());
	}
	C(e, t, { useDefault: n, reflect: r, wrapped: i }, a) {
		n && !(this._$Ej ??= /* @__PURE__ */ new Map()).has(e) && (this._$Ej.set(e, a ?? t ?? this[e]), !0 !== i || a !== void 0) || (this._$AL.has(e) || (this.hasUpdated || n || (t = void 0), this._$AL.set(e, t)), !0 === r && this._$Em !== e && (this._$Eq ??= /* @__PURE__ */ new Set()).add(e));
	}
	async _$EP() {
		this.isUpdatePending = !0;
		try {
			await this._$ES;
		} catch (e) {
			Promise.reject(e);
		}
		let e = this.scheduleUpdate();
		return e != null && await e, !this.isUpdatePending;
	}
	scheduleUpdate() {
		return this.performUpdate();
	}
	performUpdate() {
		if (!this.isUpdatePending) return;
		if (!this.hasUpdated) {
			if (this.renderRoot ??= this.createRenderRoot(), this._$Ep) {
				for (let [e, t] of this._$Ep) this[e] = t;
				this._$Ep = void 0;
			}
			let e = this.constructor.elementProperties;
			if (e.size > 0) for (let [t, n] of e) {
				let { wrapped: e } = n, r = this[t];
				!0 !== e || this._$AL.has(t) || r === void 0 || this.C(t, void 0, n, r);
			}
		}
		let e = !1, t = this._$AL;
		try {
			e = this.shouldUpdate(t), e ? (this.willUpdate(t), this._$EO?.forEach((e) => e.hostUpdate?.()), this.update(t)) : this._$EM();
		} catch (t) {
			throw e = !1, this._$EM(), t;
		}
		e && this._$AE(t);
	}
	willUpdate(e) {}
	_$AE(e) {
		this._$EO?.forEach((e) => e.hostUpdated?.()), this.hasUpdated || (this.hasUpdated = !0, this.firstUpdated(e)), this.updated(e);
	}
	_$EM() {
		this._$AL = /* @__PURE__ */ new Map(), this.isUpdatePending = !1;
	}
	get updateComplete() {
		return this.getUpdateComplete();
	}
	getUpdateComplete() {
		return this._$ES;
	}
	shouldUpdate(e) {
		return !0;
	}
	update(e) {
		this._$Eq &&= this._$Eq.forEach((e) => this._$ET(e, this[e])), this._$EM();
	}
	updated(e) {}
	firstUpdated(e) {}
};
S.elementStyles = [], S.shadowRootOptions = { mode: "open" }, S[v("elementProperties")] = /* @__PURE__ */ new Map(), S[v("finalized")] = /* @__PURE__ */ new Map(), _?.({ ReactiveElement: S }), (m.reactiveElementVersions ??= []).push("2.1.2");
// node_modules/lit-html/lit-html.js
var C = globalThis, w = (e) => e, T = C.trustedTypes, E = T ? T.createPolicy("lit-html", { createHTML: (e) => e }) : void 0, te = "$lit$", D = `lit$${Math.random().toFixed(9).slice(2)}$`, O = "?" + D, ne = `<${O}>`, k = document, A = () => k.createComment(""), j = (e) => e === null || typeof e != "object" && typeof e != "function", M = Array.isArray, re = (e) => M(e) || typeof e?.[Symbol.iterator] == "function", N = "[ 	\n\f\r]", P = /<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g, F = /-->/g, I = />/g, L = RegExp(`>|${N}(?:([^\\s"'>=/]+)(${N}*=${N}*(?:[^ \t\n\f\r"'\`<>=]|("|')|))|$)`, "g"), R = /'/g, ie = /"/g, ae = /^(?:script|style|textarea|title)$/i, oe = (e) => (t, ...n) => ({
	_$litType$: e,
	strings: t,
	values: n
}), z = oe(1), B = oe(2), V = Symbol.for("lit-noChange"), H = Symbol.for("lit-nothing"), U = /* @__PURE__ */ new WeakMap(), W = k.createTreeWalker(k, 129);
function G(e, t) {
	if (!M(e) || !e.hasOwnProperty("raw")) throw Error("invalid template strings array");
	return E === void 0 ? t : E.createHTML(t);
}
var se = (e, t) => {
	let n = e.length - 1, r = [], i, a = t === 2 ? "<svg>" : t === 3 ? "<math>" : "", o = P;
	for (let t = 0; t < n; t++) {
		let n = e[t], s, c, l = -1, u = 0;
		for (; u < n.length && (o.lastIndex = u, c = o.exec(n), c !== null);) u = o.lastIndex, o === P ? c[1] === "!--" ? o = F : c[1] === void 0 ? c[2] === void 0 ? c[3] !== void 0 && (o = L) : (ae.test(c[2]) && (i = RegExp("</" + c[2], "g")), o = L) : o = I : o === L ? c[0] === ">" ? (o = i ?? P, l = -1) : c[1] === void 0 ? l = -2 : (l = o.lastIndex - c[2].length, s = c[1], o = c[3] === void 0 ? L : c[3] === "\"" ? ie : R) : o === ie || o === R ? o = L : o === F || o === I ? o = P : (o = L, i = void 0);
		let d = o === L && e[t + 1].startsWith("/>") ? " " : "";
		a += o === P ? n + ne : l >= 0 ? (r.push(s), n.slice(0, l) + te + n.slice(l) + D + d) : n + D + (l === -2 ? t : d);
	}
	return [G(e, a + (e[n] || "<?>") + (t === 2 ? "</svg>" : t === 3 ? "</math>" : "")), r];
}, K = class e {
	constructor({ strings: t, _$litType$: n }, r) {
		let i;
		this.parts = [];
		let a = 0, o = 0, s = t.length - 1, c = this.parts, [l, u] = se(t, n);
		if (this.el = e.createElement(l, r), W.currentNode = this.el.content, n === 2 || n === 3) {
			let e = this.el.content.firstChild;
			e.replaceWith(...e.childNodes);
		}
		for (; (i = W.nextNode()) !== null && c.length < s;) {
			if (i.nodeType === 1) {
				if (i.hasAttributes()) for (let e of i.getAttributeNames()) if (e.endsWith(te)) {
					let t = u[o++], n = i.getAttribute(e).split(D), r = /([.?@])?(.*)/.exec(t);
					c.push({
						type: 1,
						index: a,
						name: r[2],
						strings: n,
						ctor: r[1] === "." ? le : r[1] === "?" ? ue : r[1] === "@" ? de : Y
					}), i.removeAttribute(e);
				} else e.startsWith(D) && (c.push({
					type: 6,
					index: a
				}), i.removeAttribute(e));
				if (ae.test(i.tagName)) {
					let e = i.textContent.split(D), t = e.length - 1;
					if (t > 0) {
						i.textContent = T ? T.emptyScript : "";
						for (let n = 0; n < t; n++) i.append(e[n], A()), W.nextNode(), c.push({
							type: 2,
							index: ++a
						});
						i.append(e[t], A());
					}
				}
			} else if (i.nodeType === 8) {
				if (i.data === O) c.push({
					type: 2,
					index: a
				});
				else {
					let e = -1;
					for (; (e = i.data.indexOf(D, e + 1)) !== -1;) c.push({
						type: 7,
						index: a
					}), e += D.length - 1;
				}
			}
			a++;
		}
	}
	static createElement(e, t) {
		let n = k.createElement("template");
		return n.innerHTML = e, n;
	}
};
function q(e, t, n = e, r) {
	if (t === V) return t;
	let i = r === void 0 ? n._$Cl : n._$Co?.[r], a = j(t) ? void 0 : t._$litDirective$;
	return i?.constructor !== a && (i?._$AO?.(!1), a === void 0 ? i = void 0 : (i = new a(e), i._$AT(e, n, r)), r === void 0 ? n._$Cl = i : (n._$Co ??= [])[r] = i), i !== void 0 && (t = q(e, i._$AS(e, t.values), i, r)), t;
}
var ce = class {
	constructor(e, t) {
		this._$AV = [], this._$AN = void 0, this._$AD = e, this._$AM = t;
	}
	get parentNode() {
		return this._$AM.parentNode;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	u(e) {
		let { el: { content: t }, parts: n } = this._$AD, r = (e?.creationScope ?? k).importNode(t, !0);
		W.currentNode = r;
		let i = W.nextNode(), a = 0, o = 0, s = n[0];
		for (; s !== void 0;) {
			if (a === s.index) {
				let t;
				s.type === 2 ? t = new J(i, i.nextSibling, this, e) : s.type === 1 ? t = new s.ctor(i, s.name, s.strings, this, e) : s.type === 6 && (t = new fe(i, this, e)), this._$AV.push(t), s = n[++o];
			}
			a !== s?.index && (i = W.nextNode(), a++);
		}
		return W.currentNode = k, r;
	}
	p(e) {
		let t = 0;
		for (let n of this._$AV) n !== void 0 && (n.strings === void 0 ? n._$AI(e[t]) : (n._$AI(e, n, t), t += n.strings.length - 2)), t++;
	}
}, J = class e {
	get _$AU() {
		return this._$AM?._$AU ?? this._$Cv;
	}
	constructor(e, t, n, r) {
		this.type = 2, this._$AH = H, this._$AN = void 0, this._$AA = e, this._$AB = t, this._$AM = n, this.options = r, this._$Cv = r?.isConnected ?? !0;
	}
	get parentNode() {
		let e = this._$AA.parentNode, t = this._$AM;
		return t !== void 0 && e?.nodeType === 11 && (e = t.parentNode), e;
	}
	get startNode() {
		return this._$AA;
	}
	get endNode() {
		return this._$AB;
	}
	_$AI(e, t = this) {
		e = q(this, e, t), j(e) ? e === H || e == null || e === "" ? (this._$AH !== H && this._$AR(), this._$AH = H) : e !== this._$AH && e !== V && this._(e) : e._$litType$ === void 0 ? e.nodeType === void 0 ? re(e) ? this.k(e) : this._(e) : this.T(e) : this.$(e);
	}
	O(e) {
		return this._$AA.parentNode.insertBefore(e, this._$AB);
	}
	T(e) {
		this._$AH !== e && (this._$AR(), this._$AH = this.O(e));
	}
	_(e) {
		this._$AH !== H && j(this._$AH) ? this._$AA.nextSibling.data = e : this.T(k.createTextNode(e)), this._$AH = e;
	}
	$(e) {
		let { values: t, _$litType$: n } = e, r = typeof n == "number" ? this._$AC(e) : (n.el === void 0 && (n.el = K.createElement(G(n.h, n.h[0]), this.options)), n);
		if (this._$AH?._$AD === r) this._$AH.p(t);
		else {
			let e = new ce(r, this), n = e.u(this.options);
			e.p(t), this.T(n), this._$AH = e;
		}
	}
	_$AC(e) {
		let t = U.get(e.strings);
		return t === void 0 && U.set(e.strings, t = new K(e)), t;
	}
	k(t) {
		M(this._$AH) || (this._$AH = [], this._$AR());
		let n = this._$AH, r, i = 0;
		for (let a of t) i === n.length ? n.push(r = new e(this.O(A()), this.O(A()), this, this.options)) : r = n[i], r._$AI(a), i++;
		i < n.length && (this._$AR(r && r._$AB.nextSibling, i), n.length = i);
	}
	_$AR(e = this._$AA.nextSibling, t) {
		for (this._$AP?.(!1, !0, t); e !== this._$AB;) {
			let t = w(e).nextSibling;
			w(e).remove(), e = t;
		}
	}
	setConnected(e) {
		this._$AM === void 0 && (this._$Cv = e, this._$AP?.(e));
	}
}, Y = class {
	get tagName() {
		return this.element.tagName;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	constructor(e, t, n, r, i) {
		this.type = 1, this._$AH = H, this._$AN = void 0, this.element = e, this.name = t, this._$AM = r, this.options = i, n.length > 2 || n[0] !== "" || n[1] !== "" ? (this._$AH = Array(n.length - 1).fill(/* @__PURE__ */ new String()), this.strings = n) : this._$AH = H;
	}
	_$AI(e, t = this, n, r) {
		let i = this.strings, a = !1;
		if (i === void 0) e = q(this, e, t, 0), a = !j(e) || e !== this._$AH && e !== V, a && (this._$AH = e);
		else {
			let r = e, o, s;
			for (e = i[0], o = 0; o < i.length - 1; o++) s = q(this, r[n + o], t, o), s === V && (s = this._$AH[o]), a ||= !j(s) || s !== this._$AH[o], s === H ? e = H : e !== H && (e += (s ?? "") + i[o + 1]), this._$AH[o] = s;
		}
		a && !r && this.j(e);
	}
	j(e) {
		e === H ? this.element.removeAttribute(this.name) : this.element.setAttribute(this.name, e ?? "");
	}
}, le = class extends Y {
	constructor() {
		super(...arguments), this.type = 3;
	}
	j(e) {
		this.element[this.name] = e === H ? void 0 : e;
	}
}, ue = class extends Y {
	constructor() {
		super(...arguments), this.type = 4;
	}
	j(e) {
		this.element.toggleAttribute(this.name, !!e && e !== H);
	}
}, de = class extends Y {
	constructor(e, t, n, r, i) {
		super(e, t, n, r, i), this.type = 5;
	}
	_$AI(e, t = this) {
		if ((e = q(this, e, t, 0) ?? H) === V) return;
		let n = this._$AH, r = e === H && n !== H || e.capture !== n.capture || e.once !== n.once || e.passive !== n.passive, i = e !== H && (n === H || r);
		r && this.element.removeEventListener(this.name, this, n), i && this.element.addEventListener(this.name, this, e), this._$AH = e;
	}
	handleEvent(e) {
		typeof this._$AH == "function" ? this._$AH.call(this.options?.host ?? this.element, e) : this._$AH.handleEvent(e);
	}
}, fe = class {
	constructor(e, t, n) {
		this.element = e, this.type = 6, this._$AN = void 0, this._$AM = t, this.options = n;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	_$AI(e) {
		q(this, e);
	}
};
(0, C.litHtmlPolyfillSupport)?.(K, J), (C.litHtmlVersions ??= []).push("3.3.3");
var pe = (e, t, n) => {
	let r = n?.renderBefore ?? t, i = r._$litPart$;
	if (i === void 0) {
		let e = n?.renderBefore ?? null;
		r._$litPart$ = i = new J(t.insertBefore(A(), e), e, void 0, n ?? {});
	}
	return i._$AI(e), i;
}, X = globalThis, Z = class extends S {
	constructor() {
		super(...arguments), this.renderOptions = { host: this }, this._$Do = void 0;
	}
	createRenderRoot() {
		let e = super.createRenderRoot();
		return this.renderOptions.renderBefore ??= e.firstChild, e;
	}
	update(e) {
		let t = this.render();
		this.hasUpdated || (this.renderOptions.isConnected = this.isConnected), super.update(e), this._$Do = pe(t, this.renderRoot, this.renderOptions);
	}
	connectedCallback() {
		super.connectedCallback(), this._$Do?.setConnected(!0);
	}
	disconnectedCallback() {
		super.disconnectedCallback(), this._$Do?.setConnected(!1);
	}
	render() {
		return V;
	}
};
Z._$litElement$ = !0, Z.finalized = !0, X.litElementHydrateSupport?.({ LitElement: Z }), (0, X.litElementPolyfillSupport)?.({ LitElement: Z }), (X.litElementVersions ??= []).push("4.2.2");
// src/types.ts
var me = {
	outdoor_temperature: ["sensor", "outdoor_temperature"],
	outdoor_average: ["sensor", "outdoor_temperature_average"],
	outdoor_average_1h: ["sensor", "outdoor_temperature_average_1h"],
	outdoor_unit_temperature: ["sensor", "outdoor_unit_temperature"],
	fan_speed_step: ["sensor", "fan_speed_step"],
	compressor_frequency: ["sensor", "compressor_frequency"],
	compressor_frequency_desired: ["sensor", "compressor_frequency_desired"],
	high_pressure: ["sensor", "high_pressure"],
	low_pressure: ["sensor", "low_pressure"],
	evaporator: ["sensor", "evaporator"],
	inverter_temperature: ["sensor", "inverter_temperature"],
	outdoor_unit_current: ["sensor", "outdoor_unit_current"],
	hot_gas: ["sensor", "hot_gas"],
	liquid_line: ["sensor", "liquid_line"],
	suction: ["sensor", "suction"],
	temperature_lift: ["sensor", "temperature_lift"],
	operating_state: ["sensor", "operating_state"],
	priority: ["sensor", "priority"],
	degree_minutes: ["sensor", "degree_minutes"],
	condenser_out: ["sensor", "condenser_out"],
	condenser_return: ["sensor", "condenser_return"],
	charge_pump_speed: ["sensor", "charge_pump_speed"],
	calculated_supply: ["sensor", "calculated_supply"],
	addition_power: ["sensor", "addition_power"],
	addition_steps: ["sensor", "addition_steps"],
	addition_supply: ["sensor", "addition_supply"],
	external_supply: ["sensor", "external_supply"],
	external_return: ["sensor", "external_return"],
	hot_water_top: ["sensor", "hot_water_top"],
	hot_water_charging: ["sensor", "hot_water_charging"],
	hot_water_mode: ["sensor", "hot_water_mode"],
	temporary_lux: ["sensor", "temporary_lux"],
	hw_start_economy: ["sensor", "hw_start_economy"],
	hw_start_normal: ["sensor", "hw_start_normal"],
	hw_start_luxury: ["sensor", "hw_start_luxury"],
	hw_stop_economy: ["sensor", "hw_stop_economy"],
	hw_stop_normal: ["sensor", "hw_stop_normal"],
	hw_stop_luxury: ["sensor", "hw_stop_luxury"],
	heat_output: ["sensor", "heat_output"],
	electric_power: ["sensor", "electric_power"],
	power_meter: ["sensor", ""],
	cop: ["sensor", "cop"],
	cop_today: ["sensor", "cop_today"],
	compressor_starts: ["sensor", "compressor_starts"],
	compressor_operating_time: ["sensor", "compressor_operating_time"],
	compressor_running: ["binary_sensor", "compressor_running"],
	supply_pump: ["binary_sensor", "supply_pump"],
	defrosting: ["binary_sensor", "defrosting"],
	alarm: ["binary_sensor", "alarm_active"],
	protection: ["binary_sensor", "outdoor_unit_protection"],
	freeze_protection: ["binary_sensor", "freeze_protection"],
	stale: ["binary_sensor", "data_stale"],
	short_cycling: ["binary_sensor", "short_cycling"]
}, he = "mhi_heatpump";
function Q(e) {
	let t = /* @__PURE__ */ new Set();
	for (let n of Object.values(e.entities ?? {})) n.platform === "mhi_heatpump" && n.device_id && t.add(n.device_id);
	return [...t];
}
function ge(e, t, n = {}) {
	let r = {};
	for (let n of Object.values(e.entities ?? {})) {
		if (n.platform !== "mhi_heatpump" || t && n.device_id !== t || !n.translation_key) continue;
		let e = n.entity_id.split(".")[0];
		for (let [t, [i, a]] of Object.entries(me)) i === e && a === n.translation_key && !r[t] && (r[t] = n.entity_id);
	}
	let i = r.electric_power ? e.states[r.electric_power]?.attributes.meter_entity : void 0;
	return typeof i == "string" && i && (r.power_meter = i), {
		...r,
		...n
	};
}
function _e(e, t) {
	let n = ve(e, t);
	if (n === void 0 || !t) return;
	let r = e.states[t]?.attributes.unit_of_measurement;
	if (r === "W") return n / 1e3;
	if (r === "kW") return n;
}
function ve(e, t) {
	let n = t ? e.states[t]?.state : void 0;
	if (n === void 0 || n === "unavailable" || n === "unknown" || n === "") return;
	let r = Number(n);
	return Number.isFinite(r) ? r : void 0;
}
function ye(e, t) {
	return !e || e <= 0 || t <= 0 ? 0 : Math.min(4, Math.max(.5, 4 - 3.5 * Math.min(e, t) / t));
}
function be(e, t) {
	return t === "off" || t === "defrost" ? "none" : e === "hot_water" ? "hot_water" : e === "heating" ? "buffer" : "none";
}
function xe(e) {
	switch (e) {
		case "economy": return ["hw_start_economy", "hw_stop_economy"];
		case "luxury": return ["hw_start_luxury", "hw_stop_luxury"];
		default: return ["hw_start_normal", "hw_stop_normal"];
	}
}
function Se(e, t = 20, n = 60) {
	return e === void 0 ? 0 : Math.min(1, Math.max(0, (e - t) / (n - t)));
}
function $(e) {
	return e === void 0 ? "var(--disabled-color, #999)" : `hsl(${Math.round(210 - 210 * Se(e, 15, 50))} 70% 50%)`;
}
// src/i18n.ts
var Ce = {
	outdoor_unit: "Outdoor unit",
	hydro_module: "Hydro module",
	compressor: "Compressor",
	evaporator: "Evaporator",
	inverter: "Inverter",
	hot_gas: "Hot gas",
	liquid: "Liquid",
	suction: "Suction",
	lift: "Lift",
	priority: "Priority",
	dm: "DM",
	flow: "Flow",
	return: "Return",
	addition: "Heater",
	supply: "Supply",
	calc: "calc.",
	buffer: "Buffer",
	floor: "Floor heating",
	hot_water: "Hot water",
	top: "Top",
	charging: "Charging",
	lux: "Temporary lux",
	start_stop: "Start / stop",
	defrost: "Defrost",
	heat: "Heat",
	estimate: "unit",
	starts: "starts",
	hours: "h",
	problem_alarm: "Alarm",
	problem_protection: "Outdoor unit protection",
	problem_freeze: "Freeze protection",
	problem_stale: "No data",
	problem_short_cycling: "Short cycling",
	no_device: "Pick an MHI heat pump device in the card editor",
	device: "Device",
	title: "Title",
	compact: "Compact layout",
	entities: "Entity overrides (role: entity_id)"
}, we = {
	outdoor_unit: "Jedn. zewnętrzna",
	hydro_module: "Moduł hydrauliczny",
	compressor: "Sprężarka",
	evaporator: "Parownik",
	inverter: "Inwerter",
	hot_gas: "Gorący gaz",
	liquid: "Ciecz",
	suction: "Ssanie",
	lift: "Podniesienie",
	priority: "Priorytet",
	dm: "SM",
	flow: "Wyjście",
	return: "Powrót",
	addition: "Grzałka",
	supply: "Zasilanie",
	calc: "wylicz.",
	buffer: "Bufor",
	floor: "Podłogówka",
	hot_water: "Ciepła woda",
	top: "Góra",
	charging: "Ładowanie",
	lux: "Tymczasowy luksus",
	start_stop: "Start / stop",
	defrost: "Odszranianie",
	heat: "Ciepło",
	estimate: "pompa",
	starts: "startów",
	hours: "h",
	problem_alarm: "Alarm",
	problem_protection: "Zabezpieczenie jedn. zewn.",
	problem_freeze: "Ochrona przed zamarzaniem",
	problem_stale: "Brak danych",
	problem_short_cycling: "Taktowanie",
	no_device: "Wybierz pompę ciepła MHI w edytorze karty",
	device: "Urządzenie",
	title: "Tytuł",
	compact: "Układ kompaktowy",
	entities: "Nadpisania encji (rola: entity_id)"
};
function Te(e, t) {
	return (e?.startsWith("pl") ? we : Ce)[t];
}
// src/editor.ts
var Ee = [
	{
		name: "device_id",
		selector: { device: { filter: { integration: he } } }
	},
	{
		name: "title",
		selector: { text: {} }
	},
	{
		name: "compact",
		selector: { boolean: {} }
	},
	{
		name: "entities",
		selector: { object: {} }
	}
], De = class extends Z {
	static {
		this.properties = {
			hass: { attribute: !1 },
			_config: { state: !0 }
		};
	}
	setConfig(e) {
		this._config = e;
	}
	_changed(e) {
		e.stopPropagation(), this.dispatchEvent(new CustomEvent("config-changed", {
			detail: { config: e.detail.value },
			bubbles: !0,
			composed: !0
		}));
	}
	render() {
		return !this.hass || !this._config ? H : z`
      <ha-form
        .hass=${this.hass}
        .data=${this._config}
        .schema=${Ee}
        .computeLabel=${(e) => Te(this.hass.language, e.name === "device_id" ? "device" : e.name)}
        @value-changed=${this._changed}
      ></ha-form>
    `;
	}
};
customElements.get("mhi-heatpump-card-editor") || customElements.define("mhi-heatpump-card-editor", De);
// src/mhi-heatpump-card.ts
var Oe = "0.0.3", ke = [
	[
		"alarm",
		"problem_alarm",
		"mdi:alarm-light-outline"
	],
	[
		"protection",
		"problem_protection",
		"mdi:shield-alert-outline"
	],
	[
		"freeze_protection",
		"problem_freeze",
		"mdi:snowflake-alert"
	],
	[
		"short_cycling",
		"problem_short_cycling",
		"mdi:sync-alert"
	],
	[
		"stale",
		"problem_stale",
		"mdi:lan-disconnect"
	]
], Ae = 120, je = "M0 -14 Q7 -4 0 0 Q-7 -4 0 -14 M14 0 Q4 7 0 0 Q4 -7 14 0 M0 14 Q-7 4 0 0 Q7 4 0 14 M-14 0 Q-4 -7 0 0 Q-4 7 -14 0", Me = "M0 -7 L2 0 L0 7 L-2 0 Z M-7 0 L0 -2 L7 0 L0 2 Z", Ne = 20, Pe = 60, Fe = class extends Z {
	constructor(...e) {
		super(...e), this._entities = {};
	}
	static {
		this.properties = {
			hass: { attribute: !1 },
			_config: { state: !0 }
		};
	}
	static getConfigElement() {
		return document.createElement("mhi-heatpump-card-editor");
	}
	static getStubConfig(e) {
		return { device_id: Q(e)[0] };
	}
	setConfig(e) {
		if (!e) throw Error("Invalid configuration");
		this._config = {
			compact: !1,
			...e
		};
	}
	getCardSize() {
		return this._config?.compact ? 6 : 8;
	}
	getGridOptions() {
		return {
			columns: 12,
			min_columns: 6
		};
	}
	willUpdate(e) {
		if ((e.has("hass") || e.has("_config")) && this.hass && this._config) {
			let e = this._config.device_id ?? Q(this.hass)[0];
			this._entities = ge(this.hass, e, this._config.entities ?? {});
		}
	}
	_t(e) {
		return Te(this.hass?.language, e);
	}
	_has(e) {
		let t = this._entities[e];
		return !!t && !!this.hass.states[t];
	}
	_state(e) {
		let t = this._entities[e], n = t ? this.hass.states[t]?.state : void 0;
		return n === "unavailable" || n === "unknown" ? void 0 : n;
	}
	_on(e) {
		return this._state(e) === "on";
	}
	_num(e) {
		return ve(this.hass, this._entities[e]);
	}
	_label(e) {
		let t = this._entities[e], n = t ? this.hass.states[t] : void 0;
		return n ? this.hass.formatEntityState ? this.hass.formatEntityState(n) : n.state : "—";
	}
	_fmt(e, t = 1, n = "") {
		let r = this._num(e);
		return r === void 0 ? "—" : `${r.toFixed(t)}${n}`;
	}
	_deg(e) {
		return this._fmt(e, 1, "°");
	}
	_moreInfo(e) {
		let t = this._entities[e];
		t && this.dispatchEvent(new CustomEvent("hass-more-info", {
			detail: { entityId: t },
			bubbles: !0,
			composed: !0
		}));
	}
	render() {
		return !this.hass || !this._config ? H : !this._entities.outdoor_temperature && !this._entities.operating_state ? z`<ha-card><div class="empty">${this._t("no_device")}</div></ha-card>` : z`
      <ha-card>
        ${this._config.title ? z`<div class="title">${this._config.title}</div>` : H} ${this._header()}
        ${this._diagram(!!this._config.compact)} ${this._footer()}
      </ha-card>
    `;
	}
	_chip(e, t, n = "", r) {
		return z`<button class="chip ${n}" @click=${() => this._moreInfo(e)}>
      ${r ? z`<ha-icon icon=${r}></ha-icon>` : H}${t}
    </button>`;
	}
	_header() {
		let e = this._state("operating_state"), t = this._has("outdoor_average_1h") ? `· Ø1h ${this._deg("outdoor_average_1h")}` : "";
		return z`
      <div class="header">
        ${this._has("operating_state") ? this._chip("operating_state", this._label("operating_state"), `state ${e ?? ""}`, "mdi:heat-pump") : H}
        ${this._has("outdoor_temperature") ? this._chip("outdoor_temperature", `${this._fmt("outdoor_temperature", 1, " °C")} ${t}`, "", "mdi:thermometer") : H}
        <span class="spacer"></span>
        ${this._has("heat_output") ? this._chip("heat_output", `${this._t("heat")} ${this._fmt("heat_output", 0, " kW")}`, "", "mdi:fire") : H}
        ${this._power()}
        ${this._has("cop") ? this._chip("cop", `COP ${this._fmt("cop", 1)}`) : H}
        ${this._has("cop_today") ? this._chip("cop_today", `COP ⌀ ${this._fmt("cop_today", 1)}`) : H}
      </div>
    `;
	}
	_power() {
		let e = _e(this.hass, this._entities.power_meter), t = _e(this.hass, this._entities.electric_power);
		if (e === void 0 && t === void 0) return H;
		if (e === void 0) return this._chip("electric_power", `≈ ${t.toFixed(2)} kW`, "", "mdi:lightning-bolt");
		let n = t === void 0 ? H : z`<span class="aside">${this._t("estimate")} ${t.toFixed(2)}</span>`;
		return this._chip("power_meter", z`${e.toFixed(2)} kW ${n}`, "", "mdi:lightning-bolt");
	}
	_text(e, t, n, r, i = "value", a = "start") {
		return B`<text class=${i} x=${n} y=${r} text-anchor=${a} @click=${() => this._moreInfo(e)}>${t}</text>`;
	}
	_lines(e, t, n, r = "start") {
		return n.filter(([e]) => this._has(e)).map(([n, i], a) => this._text(n, i, e, t + a * 14, "value", r));
	}
	_pipe(e, t, n) {
		return B`
      <path class="pipe" d=${e}></path>
      <path class="stream ${t}" d=${e} style="animation-duration:${n || 1}s"
        data-moving=${n ? "yes" : "no"}></path>
    `;
	}
	_diagram(e) {
		let t = this._on("compressor_running"), n = this._num("compressor_frequency") ?? 0, r = t ? ye(n, Ae) : 0, i = ye(this._num("charge_pump_speed") ?? (t ? 50 : 0), 100), a = be(this._state("priority"), this._state("operating_state")), o = this._num("fan_speed_step") ?? 0, s = this._on("defrosting"), c = (this._num("addition_power") ?? 0) > 0, l = this._on("supply_pump"), u = this._has("external_supply") || this._has("external_return"), d = this._has("hot_water_top") || this._has("hot_water_charging"), f = [
			["compressor_frequency", `${this._t("compressor")} ${this._fmt("compressor_frequency", 0)}${this._has("compressor_frequency_desired") ? ` / ${this._fmt("compressor_frequency_desired", 0)}` : ""} Hz`],
			["high_pressure", `HP ${this._fmt("high_pressure", 1)} · LP ${this._fmt("low_pressure", 1)} bar`],
			["evaporator", `${this._t("evaporator")} ${this._deg("evaporator")}`]
		];
		e || (f.push(["inverter_temperature", `${this._t("inverter")} ${this._deg("inverter_temperature")}`]), f.push(["outdoor_unit_current", `${this._fmt("outdoor_unit_current", 1)} A`]));
		let p = [
			["degree_minutes", `${this._t("dm")} ${this._fmt("degree_minutes", 0)}`],
			["condenser_out", `${this._t("flow")} ${this._deg("condenser_out")}`],
			["condenser_return", `${this._t("return")} ${this._deg("condenser_return")}`]
		];
		e || p.push(["addition_supply", `${this._t("supply")} ${this._deg("addition_supply")} (${this._t("calc")} ${this._deg("calculated_supply")})`]);
		let [ee, m] = xe(this._state("hot_water_mode")), h = this._num("hot_water_top"), g = this._num("hot_water_charging"), _ = (e) => {
			let t = this._num(e);
			if (t === void 0) return H;
			let n = 292 - Se(t, Ne, Pe) * 120;
			return B`<line class="tick" x1="434" x2="446" y1=${n} y2=${n} @click=${() => this._moreInfo(e)}></line>
        <text class="small" x="430" y=${n + 3} text-anchor="end">${t.toFixed(0)}</text>`;
		}, v = this._state("temporary_lux");
		return z`
      <svg class="diagram" viewBox="0 0 600 ${e ? 300 : 305}" role="img" aria-label="heat pump">
        <defs>
          <linearGradient id="hw" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stop-color=${$(h)}></stop>
            <stop offset="1" stop-color=${$(g ?? h)}></stop>
          </linearGradient>
          <linearGradient id="buffer" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stop-color=${$(this._num("external_supply"))}></stop>
            <stop offset="1" stop-color=${$(this._num("external_return"))}></stop>
          </linearGradient>
        </defs>

        <!-- outdoor unit -->
        <rect class="box" x="6" y="30" width="160" height="230" rx="10"></rect>
        <text class="label" x="16" y="48">${this._t("outdoor_unit")}</text>
        ${s ? B`<text class="badge" x="150" y="68" text-anchor="end" @click=${() => this._moreInfo("defrosting")}>❄ ${this._t("defrost")}</text>` : H}
        <g class="fan" transform="translate(86 98)" @click=${() => this._moreInfo("fan_speed_step")}>
          <circle r="34"></circle>
          <path class="blades ${o > 0 ? "spin" : ""}" style="animation-duration:${Math.max(.3, 3 - o * .3)}s"
            d=${je} transform="scale(1.9)"></path>
        </g>
        ${this._has("fan_speed_step") ? this._text("fan_speed_step", `⟳ ${this._fmt("fan_speed_step", 0)}`, 150, 132, "small", "end") : H}
        ${this._has("outdoor_unit_temperature") ? this._text("outdoor_unit_temperature", this._fmt("outdoor_unit_temperature", 1, " °C"), 86, 156, "temp", "middle") : H}
        ${this._lines(16, 178, f)}

        <!-- refrigerant circuit -->
        ${this._pipe("M 166 80 H 226", "refrigerant hot", r)}
        ${this._pipe("M 226 220 H 166", "refrigerant cold", r)}
        ${this._has("hot_gas") ? this._text("hot_gas", this._deg("hot_gas"), 196, 72, "small", "middle") : H}
        ${this._has("liquid_line") ? this._text("liquid_line", this._deg("liquid_line"), 196, 236, "small", "middle") : H}
        ${this._has("suction") ? this._text("suction", `${this._t("suction")} ${this._deg("suction")}`, 196, 250, "small", "middle") : H}
        ${this._has("temperature_lift") ? B`
          <text class="small" x="196" y="146" text-anchor="middle">${this._t("lift")}</text>
          ${this._text("temperature_lift", this._fmt("temperature_lift", 1, " K"), 196, 160, "value", "middle")}` : H}

        <!-- hydro module -->
        <rect class="box" x="226" y="30" width="160" height="230" rx="10"></rect>
        <text class="label" x="236" y="48">${this._t("hydro_module")}</text>
        ${this._has("operating_state") ? this._text("operating_state", this._label("operating_state"), 306, 78, "state-text", "middle") : H}
        ${this._has("priority") ? this._text("priority", `${this._t("priority")}: ${this._label("priority")}`, 306, 96, "value", "middle") : H}
        ${this._lines(306, 114, p, "middle")}
        <g class="pump" transform="translate(256 204)" @click=${() => this._moreInfo("charge_pump_speed")}>
          <circle r="13"></circle>
          <path class="blades ${i ? "spin" : ""}" style="animation-duration:${i || 1}s" d=${Me} transform="scale(1.4)"></path>
        </g>
        ${this._has("charge_pump_speed") ? this._text("charge_pump_speed", this._fmt("charge_pump_speed", 0, " %"), 256, 234, "small", "middle") : H}
        ${this._has("addition_power") ? B`
          <g class="heater ${c ? "on" : ""}" @click=${() => this._moreInfo("addition_power")}>
            <rect x="300" y="192" width="70" height="24" rx="4"></rect>
            <path d="M310 210 q3 -5 0 -10 M322 210 q3 -5 0 -10 M334 210 q3 -5 0 -10"></path>
            <text class="small" x="364" y="208" text-anchor="end">${this._fmt("addition_power", 1)}</text>
          </g>
          <text class="small" x="335" y="232" text-anchor="middle">${this._t("addition")} kW</text>` : H}

        <!-- diverting valve and tanks -->
        ${this._pipe("M 386 150 H 410", "water", a === "none" ? 0 : i)}
        <polygon class="valve" points="402,142 418,158 418,142 402,158" @click=${() => this._moreInfo("priority")}></polygon>
        ${u ? B`
          <g class=${a === "buffer" ? "" : "dim"}>${this._pipe("M 410 150 V 70 H 446", "water", a === "buffer" ? i : 0)}</g>
          <rect class="tank" x="446" y="40" width="54" height="104" rx="12" fill="url(#buffer)" @click=${() => this._moreInfo("external_supply")}></rect>
          <text class="label" x="473" y="34" text-anchor="middle">${this._t("buffer")}</text>
          ${this._pipe("M 500 60 H 594", "water", l ? i || 1.5 : 0)}
          ${this._pipe("M 594 124 H 500", "water return", l ? i || 1.5 : 0)}
          ${this._has("supply_pump") ? B`
            <g class="pump" transform="translate(526 60)" @click=${() => this._moreInfo("supply_pump")}>
              <circle r="10"></circle>
              <path class="blades ${l ? "spin" : ""}" d=${Me}></path>
            </g>` : H}
          ${this._has("external_supply") ? this._text("external_supply", this._deg("external_supply"), 594, 52, "value", "end") : H}
          ${this._has("external_return") ? this._text("external_return", this._deg("external_return"), 594, 140, "value", "end") : H}
          <text class="small" x="594" y="96" text-anchor="end">${this._t("floor")}</text>` : H}
        ${d ? B`
          <g class=${a === "hot_water" ? "" : "dim"}>${this._pipe("M 410 150 V 222 H 446", "water", a === "hot_water" ? i : 0)}</g>
          <rect class="tank" x="446" y=${172} width="54" height=${120} rx="14" fill="url(#hw)" @click=${() => this._moreInfo("hot_water_top")}></rect>
          <text class="label" x="473" y=${166} text-anchor="middle">${this._t("hot_water")}</text>
          ${e ? H : B`${_(ee)}${_(m)}`}
          ${this._has("hot_water_top") ? B`
            <text class="small" x="508" y=${188}>${this._t("top")}</text>
            ${this._text("hot_water_top", this._fmt("hot_water_top", 1, " °C"), 508, 204, "temp")}` : H}
          ${this._has("hot_water_charging") ? B`
            <text class="small" x="508" y=${228}>${this._t("charging")}</text>
            ${this._text("hot_water_charging", this._deg("hot_water_charging"), 508, 242)}` : H}
          ${this._has("hot_water_mode") ? this._text("hot_water_mode", this._label("hot_water_mode"), 508, 264, "small") : H}
          ${v && v !== "off" ? B`<text class="badge" x="594" y=${282} text-anchor="end" @click=${() => this._moreInfo("temporary_lux")}>${this._t("lux")}</text>` : H}` : H}
      </svg>
    `;
	}
	_footer() {
		let e = ke.filter(([e]) => this._on(e)), t = this._num("compressor_starts"), n = this._num("compressor_operating_time");
		return z`
      <div class="footer">
        ${e.map(([e, t, n]) => this._chip(e, this._t(t), "problem", n))}
        <span class="spacer"></span>
        ${t === void 0 ? H : this._chip("compressor_starts", `${t.toFixed(0)} ${this._t("starts")}`, "quiet", "mdi:counter")}
        ${n === void 0 ? H : this._chip("compressor_operating_time", `${n.toFixed(0)} ${this._t("hours")}`, "quiet", "mdi:timer-outline")}
      </div>
    `;
	}
	static {
		this.styles = o`
    :host {
      --hp-hot: var(--mhi-heatpump-hot-color, #e4572e);
      --hp-cold: var(--mhi-heatpump-cold-color, #f0a202);
      --hp-water: var(--mhi-heatpump-water-color, #3b82c4);
      --hp-pipe: var(--divider-color, rgba(127, 127, 127, 0.25));
    }
    ha-card {
      padding: 12px 12px 8px;
    }
    .title {
      font-size: 1.2em;
      font-weight: 500;
      padding: 0 4px 6px;
    }
    .empty {
      padding: 16px;
      color: var(--secondary-text-color);
    }
    .header,
    .footer {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
    }
    .spacer {
      flex: 1;
    }
    .chip {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      border: 1px solid var(--divider-color);
      border-radius: 16px;
      padding: 3px 10px;
      background: var(--card-background-color, transparent);
      color: var(--primary-text-color);
      font: inherit;
      font-size: 0.85em;
      cursor: pointer;
    }
    .chip ha-icon {
      --mdc-icon-size: 16px;
    }
    .chip.state.heating,
    .chip.state.hot_water {
      background: color-mix(in srgb, var(--hp-hot) 20%, transparent);
    }
    .chip.state.defrost {
      background: color-mix(in srgb, var(--hp-water) 25%, transparent);
    }
    .chip.problem {
      background: color-mix(in srgb, var(--error-color, #db4437) 25%, transparent);
    }
    .chip.quiet,
    .chip .aside {
      color: var(--secondary-text-color);
    }
    .diagram {
      width: 100%;
      display: block;
      margin: 6px 0;
      overflow: visible;
    }
    .box {
      fill: var(--secondary-background-color, rgba(127, 127, 127, 0.08));
      stroke: var(--divider-color);
      stroke-width: 1.5;
    }
    .pipe {
      fill: none;
      stroke: var(--hp-pipe);
      stroke-width: 8;
      stroke-linejoin: round;
    }
    .stream {
      fill: none;
      stroke-width: 3;
      stroke-linecap: round;
      stroke-dasharray: 5 9;
      animation: flow linear infinite;
    }
    .stream[data-moving="no"] {
      animation-play-state: paused;
      opacity: 0.35;
    }
    .stream.hot {
      stroke: var(--hp-hot);
    }
    .stream.cold {
      stroke: var(--hp-cold);
    }
    .stream.water {
      stroke: var(--hp-water);
    }
    .dim {
      opacity: 0.4;
    }
    @keyframes flow {
      to {
        stroke-dashoffset: -28;
      }
    }
    .tank {
      stroke: var(--primary-text-color);
      stroke-opacity: 0.4;
      stroke-width: 1.5;
      fill-opacity: 0.75;
      cursor: pointer;
    }
    .valve {
      fill: var(--card-background-color, #fff);
      stroke: var(--primary-text-color);
      stroke-opacity: 0.6;
      cursor: pointer;
    }
    .tick {
      stroke: var(--primary-text-color);
      stroke-width: 2;
      cursor: pointer;
    }
    .label,
    .small {
      fill: var(--secondary-text-color);
      font-size: 11px;
    }
    .badge {
      fill: var(--hp-water);
      font-size: 11px;
      font-weight: 600;
      cursor: pointer;
    }
    .state-text {
      fill: var(--primary-text-color);
      font-size: 16px;
      font-weight: 600;
      cursor: pointer;
    }
    .temp {
      fill: var(--primary-text-color);
      font-size: 16px;
      font-weight: 600;
      cursor: pointer;
    }
    .value {
      fill: var(--primary-text-color);
      font-size: 12px;
      cursor: pointer;
    }
    .fan,
    .pump,
    .heater {
      cursor: pointer;
    }
    .fan circle,
    .pump circle {
      fill: var(--card-background-color, #fff);
      stroke: var(--secondary-text-color);
    }
    .blades {
      fill: var(--secondary-text-color);
      transform-box: fill-box;
      transform-origin: center;
    }
    .blades.spin {
      animation: spin linear infinite;
    }
    .pump .blades.spin {
      animation-duration: 1.2s;
    }
    @keyframes spin {
      to {
        transform: rotate(360deg);
      }
    }
    .heater rect {
      fill: var(--card-background-color, #fff);
      stroke: var(--secondary-text-color);
    }
    .heater path {
      fill: none;
      stroke: var(--secondary-text-color);
      stroke-width: 1.5;
    }
    .heater.on rect {
      fill: color-mix(in srgb, var(--error-color, #db4437) 30%, transparent);
      stroke: var(--error-color, #db4437);
      filter: drop-shadow(0 0 4px var(--error-color, #db4437));
    }
    .heater.on path {
      stroke: var(--error-color, #db4437);
    }
    @media (prefers-reduced-motion: reduce) {
      .stream,
      .blades.spin {
        animation: none;
      }
    }
  `;
	}
};
if (!customElements.get("mhi-heatpump-card")) {
	customElements.define("mhi-heatpump-card", Fe);
	let e = window;
	e.customCards = e.customCards ?? [], e.customCards.push({
		type: "mhi-heatpump-card",
		name: "MHI Heat Pump",
		description: "System schematic for the MHI Heat Pump (RC-HY40 Modbus) integration",
		preview: !0,
		documentationURL: "https://github.com/kiemlicz/ha-mhi-heatpump-modbus"
	}), console.info(`%c MHI-HEATPUMP-CARD %c ${Oe} `, "background:#e4572e;color:#fff", "");
}
export { Fe as MhiHeatpumpCard };
