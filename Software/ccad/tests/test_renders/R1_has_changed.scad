$fn = 0;$fs = 0.5;

translate(v = [0, 0, 0]) {
	translate(v = [0, 0, 0]) {
		rotate(a = [0, 0, 0.0000000000]) {
			union() {
				difference() {
					difference() {
						difference() {
							difference() {
								cylinder(h = 20.7716416554, r = 14.7716416554);
								translate(v = [0, 0, 20.7716416554]) {
									sphere(r = 11.7716416554);
								}
							}
							rotate(a = [0, 0, 0.0000000000]) {
								translate(v = [3, 0, 0]) {
									translate(v = [0, 0, 7.5000000000]) {
										rotate(a = [-90, 0, 180]) {
											intersection() {
												rotate_extrude(convexity = 5) {
													translate(v = [3.0000000000, 0, 0]) {
														circle(r = 1.5000000000);
													}
												}
												translate(v = [0, 0, -3]) {
													cube(size = 6);
												}
											}
										}
									}
								}
							}
						}
						translate(v = [0, 0, 7.4970000000]) {
							cylinder(h = 3.0030000000, r = 1.5000000000);
						}
					}
					rotate(a = [0, 0, 0.0000000000]) {
						translate(v = [0, 0, 4.5000000000]) {
							translate(v = [2.9970000000, 0, 0]) {
								rotate(a = [0, 90, 0]) {
									cylinder(h = 11.7746416554, r = 1.5000000000);
								}
							}
						}
					}
				}
				translate(v = [0, 0, 20.7716416554]) {
					difference() {
						translate(v = [0, 0, -0.0030000000]) {
							cylinder(h = 38.0998326035, r = 14.7716416554);
						}
						translate(v = [0, 0, -0.0060000000]) {
							cylinder(h = 38.1058326035, r = 11.7716416554);
						}
					}
				}
			}
		}
	}
}