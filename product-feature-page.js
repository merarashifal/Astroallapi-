(function () {
	var keys = window.__VA_PRODUCT_PLAN_KEYS__;
	if (!keys || !keys.length) return;

	var planMetaAll = [
		{
			key: 'limited_vedic',
			label: 'Vedic Limited',
			icon: '/featureicon/halfglass.svg',
			chipClass: 'bgOrange fontOrange',
			desc: 'Very limited Vedic APIs for experimental websites',
		},
		{
			key: 'complete_vedic',
			label: 'Vedic Complete',
			icon: '/featureicon/kund.svg',
			chipClass: 'bgYellow fontYellow',
			desc: 'Full suite of Vedic astrology APIs for advanced use',
		},
		{
			key: 'western',
			label: 'Western',
			icon: '/featureicon/lang.svg',
			chipClass: 'pill-western',
			desc: 'Western astrology APIs for global compatibility',
		},
		{
			key: 'tarot',
			label: 'Tarot',
			icon: '/featureicon/pred.svg',
			chipClass: 'pill-tarot',
			desc: 'APIs for Tarot card readings  (with Tarot images)',
		},
	];

	var planMeta = planMetaAll.filter(function (p) {
		return keys.indexOf(p.key) !== -1;
	});
	if (!planMeta.length) return;

	var grid = document.getElementById('featureGridJS');
	if (!grid) return;

	fetch('/features/endpoints.json')
		.then(function (res) {
			return res.json();
		})
		.then(function (data) {
			var plans = data.plans;

			planMeta.forEach(function (plan) {
				var features = plans[plan.key] || [];
				var grouped;

				if (plan.key === 'western') {
					grouped = {
						Synastry: [],
						'Chart Image': [],
						Predictions: [],
						'Natal Details': [],
						'City Search': [],
					};
					features.forEach(function (f) {
						if (!f.title) return;
						var titleLower = f.title.toLowerCase();
						if (titleLower.includes('synastry') || titleLower.includes('compatibility')) {
							grouped.Synastry.push(f);
						} else if (titleLower.includes('chart')) {
							grouped['Chart Image'].push(f);
						} else if (
							titleLower.includes('daily') ||
							titleLower.includes('weekly') ||
							titleLower.includes('month') ||
							titleLower.includes('year')
						) {
							grouped.Predictions.push(f);
						} else if (titleLower.includes('geo')) {
							grouped['City Search'].push(f);
						} else {
							grouped['Natal Details'].push(f);
						}
					});
				} else {
					grouped = {};
					features.forEach(function (f) {
						if (!f.title) return;
						var group = f.level1 || 'Other';
						if (!grouped[group]) grouped[group] = [];
						grouped[group].push(f);
					});
					if (plan.key === 'complete_vedic') {
						grouped['Add ons'] = [
							{
								title: 'WordPress Plugin',
								description:
									'Complementary with Vedic Complete plan. Easily integrate VedicAstroAPI with your WordPress site. <a href="https://wordpress.org/plugins/vedicastroapi/" target="_blank" style="color:#3b82f6 !Important;text-decoration:none;">Download Plugin</a>',
							},
						];
					}
				}

				var featureList = '';
				for (var g in grouped) {
					if (!grouped[g].length) continue;
					featureList +=
						"<li class='featuresubtitle placeholderGrey body1 margin-4 fontStyle fontMedium' style='margin-top:20px;margin-bottom:12px;padding-left:8px'>" +
						g.replace(/\//g, '').replace(/-/g, ' ').replace(/\b\w/g, function (c) {
							return c.toUpperCase();
						}) +
						'</li>';
					featureList += grouped[g]
						.map(function (f) {
							return (
								"<li class='body1 margin-4 fontStyle defaultBlack fontRegular feature-tooltip' " +
								"style='margin-left:24px; position:relative; cursor:pointer;' tabindex=\"0\">" +
								f.title.charAt(0).toUpperCase() +
								f.title.slice(1) +
								'<span class="tooltip-text" style="' +
								'visibility:hidden;opacity:0;transition:opacity 0.2s;position:absolute;left:110%;top:50%;' +
								'transform:translateY(-50%);background:#222;color:#fff;padding:8px 12px;border-radius:6px;' +
								'white-space:pre-line;z-index:10;font-size:14px;min-width:180px;box-shadow:0 2px 8px rgba(0,0,0,0.15);' +
								'pointer-events:none;">' +
								(f.description ? f.description.replace(/"/g, '&quot;') : '') +
								'</span></li>'
							);
						})
						.join('');
				}

				grid.innerHTML +=
					"<div class='GridBoxBasic' style='height:auto'>" +
					"<div class='padding_24_24_12'>" +
					"<div class='feature-sticky-header' style=\"position:sticky;top:84px;z-index:2;background:#fff;padding-bottom:12px;border-bottom:1px solid #f0f0f0;\">" +
					"<div class='chip " +
					plan.chipClass +
					"'><p class='body2 margin-4 fontStyle fontRegular'>" +
					plan.label +
					'</p></div>' +
					"<img src='" +
					plan.icon +
					"' alt='" +
					plan.label +
					"' height='40px' />" +
					"<p class='h3 margin-4 fontStyle defaultBlack fontBold'>" +
					plan.label +
					" Plan</p>" +
					"<p class='body1 margin-4 fontStyle defaultBlack fontRegular'>" +
					plan.desc +
					'</p></div>' +
					"<ul class='featureList'>" +
					featureList +
					'</ul></div></div>';
			});

			document.querySelectorAll('.feature-tooltip').forEach(function (item) {
				item.addEventListener('mouseenter', function () {
					var tooltip = this.querySelector('.tooltip-text');
					if (tooltip) {
						tooltip.style.visibility = 'visible';
						tooltip.style.opacity = '1';
					}
				});
				item.addEventListener('mouseleave', function () {
					var tooltip = this.querySelector('.tooltip-text');
					if (tooltip) {
						tooltip.style.visibility = 'hidden';
						tooltip.style.opacity = '0';
					}
				});
				item.addEventListener('focus', function () {
					var tooltip = this.querySelector('.tooltip-text');
					if (tooltip) {
						tooltip.style.visibility = 'visible';
						tooltip.style.opacity = '1';
					}
				});
				item.addEventListener('blur', function () {
					var tooltip = this.querySelector('.tooltip-text');
					if (tooltip) {
						tooltip.style.visibility = 'hidden';
						tooltip.style.opacity = '0';
					}
				});
			});
		})
		.catch(function () {
			grid.innerHTML =
				"<p class='fontStyle defaultWhite body1 fontCenter'>Could not load feature list. See <a href='/features/' class='fontStyle defaultWhite' style='color:#3b82f6;'>all features</a>.</p>";
		});
})();
